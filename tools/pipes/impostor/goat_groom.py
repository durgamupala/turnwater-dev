"""Real strands on the wild goat: smooth the carved image-to-3D body, grow combed, clumped hair curves on it, and
rebuild them on the deformed body every frame. Returns set_frame(f). All geometry is ours (no third-party groom)."""
import bpy, numpy as np, math
from scipy.spatial import cKDTree
SRC = '/mnt/project-files/turnwater/nature/goat20/wild_goat_bl.glb'
K = 7  # points per strand

def smooth(v, tris, it, lam, w):
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=len(v)).clip(1)[:, None]
    for _ in range(it):
        for l in (lam, -lam * 1.03):   # Taubin: no shrink
            m = np.stack([np.bincount(e[:, 0], v[e[:, 1], k], minlength=len(v)) for k in range(3)], 1) / deg
            v = v + (m - v) * l * w[:, None]
    return v

def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def nrm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)

def build(n=170000, clip='walk', seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    S = bpy.context.scene; bpy.data.objects.remove(bpy.data.objects['Icosphere'])
    rig = bpy.data.objects['wild_goat_rig']; ob = bpy.data.objects['wild_goat_mesh']; me = ob.data
    act = bpy.data.actions[clip]; rig.animation_data_create()
    for t in rig.animation_data.nla_tracks: t.mute = True
    rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    rng = np.random.default_rng(seed)
    nv = len(me.vertices); v = np.zeros(nv * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float)
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    T = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    TL = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', TL); TL = TL.reshape(-1, 3)
    TM = np.zeros(nt, np.int32); me.loop_triangles.foreach_get('material_index', TM)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    # weld seams (glTF splits vertices at uv seams) so smoothing keeps the skin closed
    key = np.round(v / 2e-5).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    names = [g.name for g in ob.vertex_groups]; W = np.zeros((nv, len(names)), np.float32)
    for i, vt in enumerate(me.vertices):
        for g in vt.groups: W[i, g.group] = g.weight
    head = W[:, names.index('head')]; leg = W[:, [i for i, q in enumerate(names) if q.startswith('leg')]].sum(1); foot = W[:, [i for i, q in enumerate(names) if q.startswith('foot')]].sum(1); tail = W[:, [i for i, q in enumerate(names) if q.startswith('tail')]].sum(1)
    neck = W[:, names.index('neck')]
    body0 = np.zeros(nv, bool); body0[np.unique(T[TM == 0])] = True
    horn = body0 & (v[:, 2] > 1.27)   # horns and ear tips: keep their own scan surface
    face = ss(-0.42, -0.62, v[:, 1]) * ss(0.98, 1.06, v[:, 2])
    w = (1 - ss(1.17, 1.25, v[:, 2])) * (1 - 0.92 * face) * ss(0.05, 0.12, v[:, 2]) * body0
    vw = v[first]; tw = inv[T[TM == 0]]
    vw = smooth(vw, tw, 26, 0.6, w[first]); v2 = v.copy(); v2[body0] = vw[inv][body0]
    me.vertices.foreach_set('co', v2.astype(np.float32).ravel()); me.update()
    # --- roots
    tb = np.where(TM == 0)[0]; P = v2[T[tb]]; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    z = P[:, :, 2].mean(1); fz = face[T[tb]].mean(1)
    dens = ar * (1 + 1.2 * fz) * (z < 1.24) * (z > 0.075)
    tri = tb[rng.choice(len(tb), n, p=dens / dens.sum())]; r1, r2 = rng.random(n), rng.random(n); q = np.sqrt(r1); B = np.stack([1 - q, q * (1 - r2), q * r2], 1)
    vt = T[tri]; bary = lambda a: (a[vt] * (B[:, :, None] if a.ndim == 2 else B)).sum(1)
    R = bary(v2); F = nrm(np.cross(v2[vt[:, 1]] - v2[vt[:, 0]], v2[vt[:, 2]] - v2[vt[:, 0]]))
    H, L_, FT, TA, FA, NK = [bary(a.astype(float)) for a in (head, leg, foot, tail, face, neck)]
    # eyes / lids: no strands inside 1.6 cm, short to 5 cm
    ev = v2[np.unique(T[(TM == 1) | (TM == 2)])]; dE = cKDTree(ev).query(R)[0]
    nose = np.array([0.24, -0.80, 1.02]); iN = np.argmin(v2[body0 & (v2[:, 2] > 0.9)][:, 1]); nose = v2[body0 & (v2[:, 2] > 0.9)][iN]; dN = np.linalg.norm(R - nose, axis=1)
    print('nose', nose)
    # --- comb: along the back to the tail and down; down the legs; away from the nose on the face; back on the tail
    x, y, zz = R.T; legk = ss(0.62, 0.45, zz)
    d = np.stack([0.25 * np.sign(x), np.full(n, 0.9), -0.55 - 0.5 * ss(0.95, 0.6, zz)], 1)
    d = d * (1 - legk)[:, None] + np.array([0, 0.12, -1.0]) * legk[:, None]
    nk = ss(-0.28, -0.42, y) * (1 - FA); d = d * (1 - nk)[:, None] + np.stack([0.15 * np.sign(x), np.full(n, 0.35), np.full(n, -1.0)], 1) * nk[:, None]
    fd = nrm(R - nose) + np.array([0, 0.25, 0.0]); d = d * (1 - FA)[:, None] + fd * FA[:, None]
    tk = (y > 0.62) & (zz > 0.75); d[tk] = np.array([0, 0.75, -0.75])
    # low-frequency swirl so the coat is not ruled lines
    ph = rng.random((6, 3)) * 6.28; fr = rng.normal(0, 9, (6, 3)); sw = sum(np.sin((R @ fr[i])[:, None] + ph[i]) for i in range(6)) / 6; d = nrm(d) + 0.33 * sw
    d = nrm(d - F * (d * F).sum(1)[:, None])
    # --- length (m)
    ln = np.full(n, 0.034)
    ln += 0.022 * ss(0.92, 1.02, zz) * (1 - FA) * (y > -0.5) * ss(0.09, 0.02, np.abs(x - 0.02))      # dorsal ridge
    ln += 0.030 * nk * ss(1.12, 0.9, zz)                                          # throat and chest ruff
    ln += 0.022 * ss(0.62, 0.5, zz) * (1 - legk) + 0.012 * ss(0.68, 0.55, zz) * ss(0.4, 0.6, zz)    # belly fringe
    ln = ln * (1 - legk) + (0.011 + 0.016 * ss(0.3, 0.5, zz)) * legk
    ln = ln * (1 - FA) + 0.009 * FA; ln = np.where(tk, 0.075, ln)
    ln *= np.where(dE < 0.05, 0.45, 1) * np.where(dN < 0.05, 0.35, 1)
    # beard: under the chin, just behind the nose
    bd = (FA > 0.5) & (F[:, 2] < -0.25) & (dN > 0.035) & (dN < 0.12)
    ln = np.where(bd, 0.15 * (0.7 + 0.5 * rng.random(n)), ln); d[bd] = nrm(np.array([0, 0.25, -1.0]) + 0.15 * rng.normal(size=(bd.sum(), 3)))
    guard = rng.random(n) < 0.14; ln *= rng.lognormal(0, 0.20, n) * np.where(guard, 1.45, 1.0)
    keep = (dE > 0.014) & ~((dN < 0.02))
    # --- colour: scan albedo blurred to pigment zones, root dark -> tip pale, per clump and per hair variation
    im = bpy.data.images['Image_0']; IW, IH = im.size; px = np.empty(IW * IH * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(IH, IW, 4)[:, :, :3]
    px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
    ruv = (uv[TL[tri]] * B[:, :, None]).sum(1); ui = (ruv[:, 0] % 1 * IW).astype(int).clip(0, IW - 1); vi = (ruv[:, 1] % 1 * IH).astype(int).clip(0, IH - 1); col = px[vi, ui]
    ca = me.color_attributes[0]; cc = np.zeros(len(ca.data) * 4, np.float32); ca.data.foreach_get('color', cc); cc = cc.reshape(-1, 4)[:, :3]   # the coat tint lives in COLOR_0
    cv = cc[TL[tri]] if ca.domain == 'CORNER' else cc[vt]; col = col * (cv * B[:, :, None]).sum(1)
    sub = rng.choice(n, 26000, replace=False)
    ts = cKDTree(R[sub]); _, nb = ts.query(R, k=70, workers=4); col = np.mean(col[sub][nb], axis=1)
    lum = col.mean(1, keepdims=True); col = col * (0.75) + lum * np.array([1.12, 1.0, 0.84]) * 0.25; col[tk & (rng.random(n) < 0.8)] *= 0.35     # less orange than the scan: grey-fawn
    # --- clumps
    nc = 9000; ci = rng.choice(n, nc, replace=False); ct = cKDTree(R[ci]); dc, c = ct.query(R, workers=4); c = ci[c]
    clv = rng.lognormal(0, 0.16, n)[c]; hv = rng.lognormal(0, 0.18, n); col = np.clip(col * (clv * hv)[:, None], 0.004, 0.75)
    col = np.where(guard[:, None], col * np.where(rng.random(n) < 0.5, 0.4, 1.2)[:, None], col).clip(0.004, 0.8)
    lift = np.where(FA > 0.5, 0.3, 0.55)[:, None] * (1 - 0.35 * legk[:, None]); lift = np.where(bd[:, None], 0.35, lift)
    # rest strand in the root's (a, b, normal) frame: rises, bends over along the comb and droops
    s = np.linspace(0, 1, K); jit = rng.normal(0, 0.16, (n, 3)); cj = rng.normal(0, 0.28, (n, 3))[c]
    dv = nrm(d + jit * 0.6 + cj * 0.6); ang = lift * (1 - 0.65 * s)[None]                     # n x K rise angle factor
    step = dv[:, None] * np.sqrt(1 - np.clip(ang, 0, .95) ** 2)[..., None] + F[:, None] * ang[..., None]
    grav = np.array([0, 0, -1.0]) * (s ** 1.3)[None, :, None] * (ln / 0.05).clip(0, 1.6)[:, None, None] * 0.55; step = nrm(step + grav)
    crv = rng.normal(0, 0.10, (n, 1, 3)) * np.sin(s * 5 + rng.random((n, 1)) * 6)[..., None]; step = nrm(step + crv)
    off = np.concatenate([np.zeros((n, 1, 3)), np.cumsum(step[:, 1:], 1) / (K - 1)], 1) * ln[:, None, None]
    pts = R[:, None] + off; cp = pts[c]; k = (0.62 * s ** 1.6)[None, :, None] * ss(0.025, 0.006, dc)[:, None, None]
    pts = pts * (1 - k) + cp * k; off = pts - R[:, None]
    # never under the skin: push along the normal
    dep = (off * F[:, None]).sum(2); off += F[:, None] * np.maximum(0.0012 * (s > 0) - dep, 0)[..., None] * (ln[:, None, None] < 0.06)
    kI = np.where(keep)[0]; off, vtk, Bk, col, ln, F, bdk = off[kI], vt[kI], B[kI], col[kI], ln[kI], F[kI], bd[kI]; m = len(kI)
    # local frame per triangle (deforms with the skin)
    def frame(vs, vv):
        a = vs[vv[:, 0]]; e1 = nrm(vs[vv[:, 1]] - a); nn = nrm(np.cross(e1, vs[vv[:, 2]] - a)); return np.stack([e1, np.cross(nn, e1), nn], 2)
    loc = np.einsum('nkj,nji->nki', off, frame(v2, vtk))
    cu = bpy.data.hair_curves.new('fur'); cu.add_curves([K] * m); co = bpy.data.objects.new('fur', cu); S.collection.objects.link(co)
    rad = np.linspace(1, 0.18, K)[None] * np.where(ln > 0.05, 5.2e-5, 4.4e-5)[:, None] * 3.4      # ~0.3 mm at the root: thick, so 170 k hairs cover like a real coat's ~2 M
    a = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', rad.astype(np.float32).ravel())
    tip = np.stack([np.interp(s, [0, 0.35, 1], [0.42, 0.75, 1.0])] * 3, 1)[None]; C = np.ones((m, K, 4), np.float32); C[:, :, :3] = ((col[:, None] * tip).clip(0, 0.85)) ** 1.3; print('coat', col.mean(0), C[:, :, :3].mean((0, 1)))   # hair 'Color' is after many bounces between hairs; a coat reads paler, so ask for a deeper pigment
    a = cu.attributes.new('hcol', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', C.ravel())
    hm = bpy.data.materials.new('fur'); hm.use_nodes = True; nt_ = hm.node_tree; nt_.nodes.clear()
    out = nt_.nodes.new('ShaderNodeOutputMaterial'); h = nt_.nodes.new('ShaderNodeBsdfHairPrincipled'); at = nt_.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'hcol'
    h.parametrization = 'COLOR'; nt_.links.new(at.outputs['Color'], h.inputs['Color']); h.inputs['Roughness'].default_value = 0.42; h.inputs['Radial Roughness'].default_value = 0.55; h.inputs['Random Roughness'].default_value = 0.3; h.inputs['IOR'].default_value = 1.42
    nt_.links.new(h.outputs[0], out.inputs[0]); cu.materials.append(hm)
    # skin under the coat: the same blurred pigment, darker; the scan's own texture only on horns, ears, face, hooves
    kd = cKDTree(R[kI]); _, sb = kd.query(v2, k=24, workers=4); raw = col.mean(0); sk = np.ones((nv, 4), np.float32); sk[:, :3] = np.median(col[sb], axis=1) * 0.5
    ta = me.attributes.new('skin', 'FLOAT_COLOR', 'POINT'); ta.data.foreach_set('color', sk.ravel()); tm = me.attributes.new('skinm', 'FLOAT', 'POINT'); tm.data.foreach_set('value', (w * ss(0.08, 0.12, v2[:, 2])).astype(np.float32))
    # drop the card locks (real strands replace them); body texture -> dull skin / undercoat below the hair
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 3], context='FACES'); nv2 = len(bm.verts); bm.to_mesh(me); bm.free()
    mt = bpy.data.materials['Material_0']; n_ = mt.node_tree; bs = next(q for q in n_.nodes if q.type == 'BSDF_PRINCIPLED'); bs.inputs['Specular IOR Level'].default_value = 0.2
    nm = next((q for q in n_.nodes if q.type == 'NORMAL_MAP'), None)
    if nm: nm.inputs['Strength'].default_value = 0.35
    a1 = n_.nodes.new('ShaderNodeAttribute'); a1.attribute_name = 'skin'; a2 = n_.nodes.new('ShaderNodeAttribute'); a2.attribute_name = 'skinm'; mx = n_.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    src = bs.inputs['Base Color'].links[0].from_socket; n_.links.new(a2.outputs['Fac'], mx.inputs[0]); n_.links.new(src, mx.inputs[6]); n_.links.new(a1.outputs['Color'], mx.inputs[7]); n_.links.new(mx.outputs[2], bs.inputs['Base Color'])
    print('strands', m, 'verts', nv, nv2)
    def set_frame(f):
        S.frame_set(int(f), subframe=f - int(f)); dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); em = oe.to_mesh(); a = np.zeros(len(em.vertices) * 3, np.float32); em.vertices.foreach_get('co', a); a = a.reshape(-1, 3).astype(float)
        M = np.array(oe.matrix_world); a = a @ M[:3, :3].T + M[:3, 3]; oe.to_mesh_clear()
        if len(a) != nv: a = remap(a)
        r = (a[vtk] * Bk[:, :, None]).sum(1); p = r[:, None] + np.einsum('nki,nji->nkj', loc, frame(a, vtk))
        cu.attributes['position'].data.foreach_set('vector', p.astype(np.float32).ravel()); cu.update_tag(); return a
    # vertices of the locks were removed: map old index -> new (order is kept)
    used = np.zeros(nv, bool); used[np.unique(T[TM != 3])] = True; idx = np.cumsum(used) - 1
    def remap(a): out_ = np.zeros((nv, 3)); out_[used] = a[idx[used]] if used.sum() == len(a) else (_ for _ in ()).throw(RuntimeError((used.sum(), len(a)))); return out_
    return S, rig, ob, co, set_frame, float(act.frame_range[1])
