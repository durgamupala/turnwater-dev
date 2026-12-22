#!/usr/bin/env python3
"""A crowd body (game/src/fight/crowd.ts) from a rigged person: three light meshes that each draw a whole line of
fighters in one call.

  build_body.py IN.glb OUT.glb [--axe axe.glb --grip grip.json] [--stoop "Head:x:-8"] [--tris 10000,3000,900] [--tex 1024,512,256]

IN.glb and axe.glb come from unpack.mjs (plain floats, PNG). What it does:
  1. every primitive goes to one rest pose in metres (y up, facing +z); the fingers and toe leaves ride on their hand or
     foot (the fight plays no finger tracks), so 22 bones are left
  2. faces nobody can see (the body under the coat, inner walls) are dropped: they would only poke through once reduced
  3. quadric reduction on the welded surface, then a fresh UV layout (reducing across the old seams tore them)
  4. colour, normals and bone weights are taken from the nearest point of the full-detail surface
The axe is the last run of triangles in each mesh, so the runtime can leave it out (extras.axe = first axe index).
Needs: numpy scipy pillow embreex trimesh xatlas fast_simplification
"""
import argparse, io, json, struct
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import trimesh, xatlas, fast_simplification
from trimesh.ray.ray_pyembree import RayMeshIntersector

KEEP = ('root pelvis spine_01 spine_02 spine_03 clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r hand_r '
        'neck_01 Head thigh_l calf_l foot_l ball_l thigh_r calf_r foot_r ball_r').split()
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(s, path):
        d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]
        s.j = json.loads(d[20:20 + n]); s.b = d[28 + n:]
        s.tex = {}

    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; t = np.dtype(CT[a['componentType']]); c = NC[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride') or t.itemsize * c
        raw = np.lib.stride_tricks.as_strided(np.frombuffer(s.b, np.uint8, offset=off, count=st * (a['count'] - 1) + t.itemsize * c), (a['count'], t.itemsize * c), (st, 1))
        o = np.ascontiguousarray(raw).view(t).reshape(a['count'], c)
        if a.get('normalized'): o = o.astype(np.float32) / np.iinfo(t).max
        return o

    def image(s, tex):
        if tex not in s.tex:
            v = s.j['bufferViews'][s.j['images'][s.j['textures'][tex]['source']]['bufferView']]
            s.tex[tex] = np.asarray(Image.open(io.BytesIO(s.b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB'))
        return s.tex[tex]


def quat(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q); m = np.eye(4)
    m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return m


def local(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    m = quat(n.get('rotation', [0, 0, 0, 1])); m[:3, :3] *= np.array(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0]); return m


lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
enc = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


def sample(img, uv):
    """bilinear, repeating, in linear light"""
    h, w = img.shape[:2]; x = uv[:, 0] * w - 0.5; y = uv[:, 1] * h - 0.5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    g = lambda yy, xx: lin(img[yy % h, xx % w] / 255.0)
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy


class Surface:
    """triangles from many primitives with what is needed to colour a point on them"""
    def __init__(s): s.P, s.N, s.W, s.UV, s.C, s.F, s.M, s.mats, s.n = [], [], [], [], [], [], [], [], 0

    def add(s, g, p, P, N, W):
        a = p['attributes']; k = len(P); f = g.acc(p['indices']).reshape(-1, 3).astype(np.int64)
        s.P.append(P); s.N.append(N); s.W.append(W); s.UV.append(g.acc(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else np.zeros((k, 2)))
        s.C.append(g.acc(a['COLOR_0'])[:, :3].astype(float) if 'COLOR_0' in a else np.ones((k, 3)))
        m = g.j['materials'][p['material']].get('pbrMetallicRoughness', {}); t = m.get('baseColorTexture')
        s.mats.append((g.image(t['index']) if t else None, np.array(m.get('baseColorFactor', [1, 1, 1, 1])[:3])))
        s.F.append(f + s.n); s.M.append(np.full(len(f), len(s.mats) - 1)); s.n += k

    def done(s):
        for k in 'PNWUCFM': setattr(s, k if k != 'U' else 'UV', np.concatenate(getattr(s, k if k != 'U' else 'UV')))
        s.N /= np.maximum(np.linalg.norm(s.N, axis=1, keepdims=True), 1e-9); return s

    def points(s, faces, n, rng):
        """n points spread evenly over the given faces: place, normal, weights, linear colour"""
        t = s.P[s.F[faces]]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); pick = faces[rng.choice(len(faces), n, p=ar / ar.sum())]
        r = np.sqrt(rng.random(n)); q = rng.random(n); b = np.stack([1 - r, r * (1 - q), r * q], 1)[:, :, None]; v = s.F[pick]
        at = lambda A: (A[v] * b).sum(1)
        uv, col, m = at(s.UV), at(s.C), s.M[pick]
        for i, (img, k) in enumerate(s.mats):
            w = np.where(m == i)[0]
            if len(w): col[w] *= k if img is None else sample(img, uv[w]) * k
        nn = at(s.N); return at(s.P), nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9), at(s.W), col


def seen(P, F, dirs=320, need=3):
    """faces that at least `need` of the directions round the body can see"""
    t = trimesh.Trimesh(P, F, process=False); ray = RayMeshIntersector(t); c = P[F].mean(1); i = np.arange(dirs) + 0.5; ph = np.arccos(1 - 2 * i / dirs); th = np.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1); hits = np.zeros(len(F), int)
    for d in D: hits += ~ray.intersects_any(c + d * 0.002, np.broadcast_to(d, c.shape))
    ok = hits >= need
    for _ in range(2):   # and their neighbours, so the kept surface has no pinholes
        v = np.zeros(len(P), bool); v[F[ok].ravel()] = True; ok = v[F].any(1)
    return ok


def weld(P, F, tol=1e-4):
    _, ix, inv = np.unique(np.round(P / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True); F = inv.ravel()[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; return P[ix], F


def reduce(P, F, n):
    P, F = weld(P, F)
    if len(F) > n: P, F = fast_simplification.simplify(P.astype(np.float32), F.astype(np.int32), target_count=int(n), agg=4)
    return np.asarray(P, float), np.asarray(F, np.int64)


class Near:
    def __init__(s, pts): s.P, s.N, s.W, s.C = pts; s.t = cKDTree(s.P)

    def at(s, p, n, k=6):
        """the nearest full-detail points on the same side of the surface, blended"""
        d, i = s.t.query(p, k=k, workers=-1); w = 1 / (d + 5e-4); w *= np.where(np.einsum('ijk,ik->ij', s.N[i], n) > 0.2, 1, 1e-3); w /= w.sum(1, keepdims=True); return i, w[:, :, None]


def bake(P, N, F, UV, near, size):
    """texture: every covered texel's 3D point looks up the full-detail colour; then the charts bleed outward"""
    pos = np.zeros((size, size, 3)); nrm = np.zeros((size, size, 3)); on = np.zeros((size, size), bool); T = UV[F] * size
    for f, t in zip(F, T):
        x0, y0 = np.maximum(np.floor(t.min(0) - 1).astype(int), 0); x1, y1 = np.minimum(np.ceil(t.max(0) + 1).astype(int), size)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); e1, e2 = t[1] - t[0], t[2] - t[0]; det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9: continue
        u = ((X - t[0, 0]) * e2[1] - (Y - t[0, 1]) * e2[0]) / det; v = ((Y - t[0, 1]) * e1[0] - (X - t[0, 0]) * e1[1]) / det
        m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        if not m.any(): continue
        yy, xx = Y[m].astype(int), X[m].astype(int); b = np.stack([1 - u[m] - v[m], u[m], v[m]], 1)
        pos[yy, xx] = b @ P[f]; nrm[yy, xx] = b @ N[f]; on[yy, xx] = True
    i, w = near.at(pos[on], nrm[on]); img = np.zeros((size, size, 3)); img[on] = (near.C[i] * w).sum(1)
    from scipy.ndimage import distance_transform_edt
    ix = distance_transform_edt(~on, return_distances=False, return_indices=True); img = img[ix[0], ix[1]]
    return (enc(np.clip(img, 0, 1)) * 255 + 0.5).astype(np.uint8), on.mean()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--axe'); ap.add_argument('--grip'); ap.add_argument('--stoop', default='')
    ap.add_argument('--tris', default='10000,3000,900'); ap.add_argument('--tex', default='1024,512,256'); ap.add_argument('--axetris', default='500,160,40'); a = ap.parse_args()
    rng = np.random.default_rng(7); g = Glb(a.src); J = g.j; nodes = J['nodes']; name = {n.get('name'): i for i, n in enumerate(nodes)}; par = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    grip = json.load(open(a.grip)) if a.grip else None
    if grip:   # the fingers closed round the haft, set once
        for b, q in (grip.get('fingers') or {}).items():
            if b in name: nodes[name[b]]['rotation'] = q
    world = {}
    def W(i):
        if i not in world: world[i] = (W(par[i]) if i in par else np.eye(4)) @ local(nodes[i])
        return world[i]
    ride = {}
    def rider(i):   # the kept bone a joint is carried by
        if i not in ride: ride[i] = KEEP.index(nodes[i]['name']) if nodes[i].get('name') in KEEP else rider(par[i])
        return ride[i]
    body = Surface()
    for n in nodes:
        if 'mesh' not in n or 'skin' not in n: continue
        sk = J['skins'][n['skin']]; ibm = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); M = np.stack([W(j) for j in sk['joints']]) @ ibm; to = np.array([rider(j) for j in sk['joints']])
        for p in J['meshes'][n['mesh']]['primitives']:
            at = p['attributes']; v = g.acc(at['POSITION']).astype(float); nn = g.acc(at['NORMAL']).astype(float); ji = g.acc(at['JOINTS_0']).astype(int); jw = g.acc(at['WEIGHTS_0']).astype(float); jw /= jw.sum(1, keepdims=True)
            B = np.einsum('ij,ijkl->ikl', jw, M[ji]); P = np.einsum('ijk,ik->ij', B[:, :3, :3], v) + B[:, :3, 3]; N = np.einsum('ijk,ik->ij', B[:, :3, :3], nn)
            w = np.zeros((len(v), len(KEEP))); np.add.at(w, (np.arange(len(v))[:, None], to[ji]), jw); body.add(g, p, P, N, w)
    body.done(); vis = seen(body.P, body.F); F = body.F[vis]; print(f'{a.src}: {len(body.F)} tris, {vis.sum()} in sight, height {np.ptp(body.P[:, 1]):.3f} m')
    near = Near(body.points(np.where(vis)[0], 1_500_000, rng)); axe = None
    if a.axe:
        g2 = Glb(a.axe); axe = Surface(); H = KEEP.index('hand_r'); hw = W(name['hand_r'])
        P0 = [g2.acc(p['attributes']['POSITION']).astype(float) for n in g2.j['nodes'] if 'mesh' in n for p in g2.j['meshes'][n['mesh']]['primitives']]; allp = np.concatenate(P0); c = (allp.min(0) + allp.max(0)) / 2; s = 0.2 * (grip or {}).get('scale', 1) / np.ptp(allp, axis=0).max(); print('axe', s * np.ptp(allp, axis=0).max(), 'm')
        ax = grip or {}; G = quat(ax.get('quaternion', [0.6482, -0.2927, 0.6437, 0.2825])); G[:3, 3] = ax.get('position', [-0.0729, 0.2416, 0.0458]); G = hw @ G   # t_man4's solved grip (tribe_combat v7)
        for n in g2.j['nodes']:
            if 'mesh' not in n: continue
            for p in g2.j['meshes'][n['mesh']]['primitives']:
                v = (g2.acc(p['attributes']['POSITION']).astype(float) - c) * s; w = np.zeros((len(v), len(KEEP))); w[:, H] = 1
                axe.add(g2, p, v @ G[:3, :3].T + G[:3, 3], g2.acc(p['attributes']['NORMAL']).astype(float) @ G[:3, :3].T, w)
        axe.done(); anear = Near(axe.points(np.arange(len(axe.F)), 200_000, rng))
    lods = []; tex = [int(x) for x in a.tex.split(',')]; at = [int(x) for x in a.axetris.split(',')]
    for L, n in enumerate(int(x) for x in a.tris.split(',')):
        P, f = reduce(body.P, F, n); k = len(P); nb = len(f)
        if axe: Q, h = reduce(axe.P, axe.F, at[L]); P = np.concatenate([P, Q]); f = np.concatenate([f, h + k])
        t = trimesh.Trimesh(P, f, process=False); gn = np.array(t.vertex_normals); ref = near.at(P, gn); N = (near.N[ref[0]] * ref[1]).sum(1); w = (near.W[ref[0]] * ref[1]).sum(1)
        if axe: r2 = anear.at(P[k:], gn[k:]); N[k:] = gn[k:]; w[k:] = (anear.W[r2[0]] * r2[1]).sum(1)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        at_ = xatlas.Atlas(); at_.add_mesh(P.astype(np.float32), f.astype(np.uint32), N.astype(np.float32)); po = xatlas.PackOptions(); po.resolution = tex[L]; po.padding = 3 if tex[L] > 300 else 2; po.bilinear = True; at_.generate(pack_options=po)
        vm, f2, uv = at_[0]; f2 = f2.astype(np.int64); P, N, w = P[vm], N[vm], w[vm]
        both = near
        if axe: both = Near(tuple(np.concatenate([x, y]) for x, y in zip((near.P, near.N, near.W, near.C), (anear.P, anear.N, anear.W, anear.C))))
        img, fill = bake(P, N, f2, uv, both, tex[L])
        ji = np.argsort(-w, 1)[:, :4]; jw = np.take_along_axis(w, ji, 1); jw[jw < 0.02] = 0; jw /= jw.sum(1, keepdims=True); ji[jw == 0] = 0
        lods.append((P, N, uv, ji, jw, f2, img, nb * 3)); print(f'  LOD{L}: {len(f2)} tris ({len(f2) - nb} axe), {len(P)} verts, texture {tex[L]} filled {fill:.2f}')
    write(a.out, lods, [nodes[name[b]] for b in KEEP], [KEEP.index(nodes[par[name[b]]]['name']) if nodes[par.get(name[b], 0)].get('name') in KEEP and name[b] in par else -1 for b in KEEP], np.stack([W(name[b]) for b in KEEP]), a.stoop)


def write(out, lods, bones, parent, world, stoop):
    buf = bytearray(); views, accs, imgs = [], [], []
    def view(b, **k):
        while len(buf) % 4: buf.append(0)
        views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b), **k}); buf.extend(b); return len(views) - 1
    def acc(x, t, ty, target=34962, **k):
        x = np.ascontiguousarray(x, dtype=t); accs.append({'bufferView': view(x.tobytes(), **({'target': target} if target else {})), 'componentType': {v: c for c, v in CT.items()}[t], 'count': len(x), 'type': ty, **k}); return len(accs) - 1
    nodes = [{'name': b['name'], **{k: b[k] for k in ('translation', 'rotation', 'scale') if k in b}} for b in bones]
    for i, p in enumerate(parent):
        if p >= 0: nodes[p].setdefault('children', []).append(i)
    skin = {'joints': list(range(len(nodes))), 'inverseBindMatrices': acc(np.linalg.inv(world).transpose(0, 2, 1).reshape(-1, 16), np.float32, 'MAT4', None)}
    top = [i for i, p in enumerate(parent) if p < 0]; meshes, mats, texs = [], [], []
    for L, (P, N, uv, ji, jw, f, img, axe) in enumerate(lods):
        b = io.BytesIO(); Image.fromarray(img).save(b, 'PNG'); imgs.append({'mimeType': 'image/png', 'bufferView': view(b.getvalue()), 'name': f'lod{L}'}); texs.append({'source': L, 'sampler': 0})
        mats.append({'name': f'crowd{L}', 'pbrMetallicRoughness': {'baseColorTexture': {'index': L}, 'metallicFactor': 0, 'roughnessFactor': 0.85}, 'doubleSided': True})
        meshes.append({'name': f'LOD{L}', 'primitives': [{'attributes': {'POSITION': acc(P, np.float32, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': acc(N, np.float32, 'VEC3'), 'TEXCOORD_0': acc(uv, np.float32, 'VEC2'), 'JOINTS_0': acc(ji, np.uint8, 'VEC4'), 'WEIGHTS_0': acc(jw, np.float32, 'VEC4')},
                                                        'indices': acc(f.ravel(), np.uint32, 'SCALAR', 34963), 'material': L}]})
        nodes.append({'name': f'LOD{L}', 'mesh': L, 'skin': 0, 'extras': {'axe': int(axe)}}); top.append(len(nodes) - 1)
    j = {'asset': {'version': '2.0', 'generator': 'turnwater crowd build_body.py'}, 'scene': 0, 'scenes': [{'nodes': top, 'extras': {'stoop': stoop}}], 'nodes': nodes, 'meshes': meshes, 'materials': mats, 'textures': texs, 'images': imgs,
         'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'skins': [skin], 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    js = json.dumps(j).encode(); js += b' ' * (-len(js) % 4); buf.extend(b'\0' * (-len(buf) % 4))
    open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + buf)


if __name__ == '__main__': main()
