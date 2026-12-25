"""Even out the baked light on foliage: blender python leaves.py LITDIR GROUP [material ...]
A leaf face far off has only two to four pixels of light, and some get none and turn black. Each corner takes the
light of the brighter faces that meet there and look the same way; the face is painted from its three corners.
Works on LITDIR/clean_GROUP.npy, run once after light.py."""
import sys

import bpy
import numpy as np

a = sys.argv[1:]; lit, g, names = a[0], a[1], a[2:] or ['tree']
bpy.ops.wm.open_mainfile(filepath=f'{lit}/lit_{g}.blend'); me = bpy.data.objects[f'all_{g}'].data; me.calc_loop_triangles()
co = np.zeros((len(me.vertices), 3)); uv = np.zeros((len(me.loops), 2))
L = np.array([t.loops[:] for t in me.loop_triangles]); V = np.array([t.vertices[:] for t in me.loop_triangles]); M = np.array([t.material_index for t in me.loop_triangles]); N = np.array([t.normal[:] for t in me.loop_triangles])
me.vertices.foreach_get('co', co.reshape(-1)); me.uv_layers['light'].data.foreach_get('uv', uv.reshape(-1))
C = np.load(f'{lit}/clean_{g}.npy').astype('f4'); H = C.shape[0]; T = uv[L] * H - .5; tree = np.isin(M, [i for i, m in enumerate(me.materials) if m.name in names])
S = lambda p: C[np.clip(np.rint(p[..., 1]).astype(int), 0, H - 1), np.clip(np.rint(p[..., 0]).astype(int), 0, H - 1)]
idx = np.flatnonzero(tree); face = S(T[idx].mean(1)); lum = face.mean(1); at = {}
for f, i in enumerate(idx):
    for v in V[i]: at.setdefault(tuple(np.round(co[v], 2)), []).append(f)
out = C.copy(); painted = 0
for f, i in enumerate(idx):
    col = []
    for v in V[i]:
        k = np.array(at[tuple(np.round(co[v], 2))]); k = k[N[idx[k]] @ N[i] > .25]; k = k[lum[k] >= np.quantile(lum[k], .45) - 1e-6]; col.append(face[k].mean(0))
    col = np.array(col); t = T[i]; x0, y0 = np.maximum(0, np.floor(t.min(0) - 1)).astype(int); x1, y1 = np.minimum(H - 1, np.ceil(t.max(0) + 1)).astype(int)
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
    if abs(d) < 1e-6: continue
    b = ((X - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (Y - t[0, 1])) / d; c = ((t[1, 0] - t[0, 0]) * (Y - t[0, 1]) - (X - t[0, 0]) * (t[1, 1] - t[0, 1])) / d; w = np.stack([1 - b - c, b, c], -1)
    e = np.array([np.linalg.norm(t[(j + 1) % 3] - t[(j + 2) % 3]) for j in range(3)]) / abs(d)          # one pixel, counted in each weight
    k = (w > -.75 * e).all(-1); q = np.clip(w, 0, 1); q /= q.sum(-1, keepdims=True); out[Y[k], X[k]] = (q @ col)[k]; painted += 1
# thin faces of the land (field ends, folds of the far bank): only those much darker than all round them
C = out.copy(); land = np.flatnonzero(np.isin(M, [i for i, m in enumerate(me.materials) if m.name in ('hill', 'hay', 'ley', 'mead', 'rock')])); lf = S(T[land].mean(1)); ll = lf.mean(1); at2 = {}
for f, i in enumerate(land):
    for v in V[i]: at2.setdefault(tuple(np.round(co[v], 2)), []).append(f)
mended = 0
for f, i in enumerate(land):
    t = T[i]; e = t[[1, 2, 0]] - t; area = abs(e[0, 0] * e[1, 1] - e[0, 1] * e[1, 0]) / 2; far = np.linalg.norm(e, axis=1).max()
    if 2 * area / max(far, 1e-6) > 2.5: continue          # wider than two and a half pixels: its own light is good
    k = np.unique(np.concatenate([at2[tuple(np.round(co[v], 2))] for v in V[i]])); k = k[(k != f) & (N[land[k]] @ N[i] > .5)]
    if len(k) < 2 or ll[f] > .5 * np.median(ll[k]): continue
    x0, y0 = np.maximum(0, np.floor(t.min(0) - .5)).astype(int); x1, y1 = np.minimum(H - 1, np.ceil(t.max(0) + .5)).astype(int); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = [(e[j, 0] * (Y - t[j, 1]) - e[j, 1] * (X - t[j, 0])) / max(np.linalg.norm(e[j]), 1e-6) * np.sign(e[0, 0] * e[1, 1] - e[0, 1] * e[1, 0]) for j in range(3)]
    q = np.minimum(np.minimum(*d[:2]), d[2]) > -.75; out[Y[q], X[q]] = np.median(lf[k], 0); mended += 1
print('LAND', mended, 'thin dark faces mended')
np.save(f'{lit}/clean_{g}.npy', out.astype('f2')); C = out; print('LEAVES', painted, 'faces; dark before', int((lum < .02).sum()), 'after', int((S(T[idx].mean(1)).mean(1) < .02).sum()))
