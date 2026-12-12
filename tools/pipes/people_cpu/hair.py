"""Strand hair grown on the CC0 MakeHuman scalp helper: guides grown against the head, children clumped round them.
Styles: loose (falls from the crown), braid (pulled back to a tie, three-strand braid down the back).
Also beards, brows and a scalp tint so skin never shows through as bald patches.
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import shading


def make_curves(name, strands, root_radius, material, tip_ratio=0.35):
    strands = [np.asarray(s, dtype=np.float32) for s in strands if len(s) >= 2]
    if not strands:
        return None
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([len(s) for s in strands])
    pos = np.concatenate(strands).ravel()
    hc.position_data.foreach_set("vector", pos)
    rad = np.concatenate([np.linspace(root_radius, root_radius * tip_ratio, len(s)) for s in strands]).astype(np.float32)
    if "radius" not in hc.attributes:
        hc.attributes.new("radius", "FLOAT", "POINT")
    hc.attributes["radius"].data.foreach_set("value", rad)
    ob = bpy.data.objects.new(name, hc)
    bpy.context.scene.collection.objects.link(ob)
    hc.materials.append(material)
    return ob


def faces_of_group(base, name):
    gi = base["group_names"].index(name)
    return [f for f, g in zip(base["faces"], base["face_group"]) if g == gi]


def sample_surface(P, faces, n, rng, weight_fn=None):
    tris = []
    for f in faces:
        for k in range(1, len(f) - 1):
            tris.append((f[0], f[k], f[k + 1]))
    tris = np.array(tris)
    a, b, c = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if weight_fn is not None:
        area = area * weight_fn((a + b + c) / 3)
    p = area / area.sum()
    pick = rng.choice(len(tris), n, p=p)
    u, v = rng.random(n), rng.random(n)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    pts = a[pick] + (b[pick] - a[pick]) * u[:, None] + (c[pick] - a[pick]) * v[:, None]
    nrm = np.cross(b[pick] - a[pick], c[pick] - a[pick])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    return pts, nrm


class Head:
    def __init__(self, ctx):
        self.P = ctx["posed"]
        self.bvh = BVHTree.FromPolygons([tuple(v) for v in self.P], [tuple(f) for f in ctx["faces"]])
        hv = self.P[ctx["body_vidx"]]
        top = hv[:, 2].max()
        cap = hv[hv[:, 2] > top - 0.13]
        self.top = top
        self.c = np.array([0.0, cap[:, 1].mean(), top - 0.1])

    def clear(self, q, clearance):
        loc, nrm, _, _ = self.bvh.find_nearest(Vector(q))
        if loc is None:
            return q, None
        d = (Vector(q) - loc).dot(nrm)
        if d < clearance:
            q = np.array(loc + nrm * clearance)
        return q, np.array(nrm)


def grow_guide(head, root, nrm, comb, length, steps, clearance, gravity_fn, rng, tie=None):
    pts = [root.copy()]
    p = root + nrm * clearance * 0.6
    pts.append(p.copy())
    seg = length / steps
    d = comb.copy()
    for s in range(steps - 1):
        t = s / steps
        g = gravity_fn(t, p)
        if tie is not None:
            to = tie - p
            dist = np.linalg.norm(to)
            if dist < 0.01:
                pts.append(tie.copy())
                break
            want = to / dist
            seg_s = min(seg, dist)
        else:
            want = d * (1 - g) + np.array([0, 0, -1.0]) * g
            seg_s = seg
        want = want + rng.normal(0, 0.05, 3)
        want /= np.linalg.norm(want)
        p, n = head.clear(p + want * seg_s, clearance)
        if n is not None and tie is None:
            # slide along the surface instead of digging into it
            d = want - n * min(0.0, float(np.dot(want, n)))
            d /= np.linalg.norm(d) + 1e-9
        pts.append(p.copy())
    return np.array(pts)


def children(guides, guide_roots, roots, nrms, rng, clump=0.75, frizz=0.0015, follow=None):
    """Each child copies its nearest guide's path, offset at the root and pulled in towards the tip."""
    from scipy.spatial import cKDTree
    tree = cKDTree(guide_roots)
    _, gi = tree.query(roots)
    out = []
    for r, g in zip(roots, gi):
        path = guides[g]
        n = len(path)
        t = np.linspace(0, 1, n)[:, None]
        off = r - path[0]
        c = clump * (0.6 + 0.4 * rng.random())
        child = path + off * (1 - c * t)
        child = child + rng.normal(0, frizz, (n, 3)) * t
        out.append(child)
    return out


def scalp_roots(ctx, head, n, rng, hairline_back=0.0):
    base = ctx["base"]
    faces = faces_of_group(base, "helper-hair")
    P = ctx["posed"]
    c = head.c

    top = head.top

    def keep(x):
        # hairline: high at the forehead, lower at the temples, low at the nape
        back = np.clip((x[:, 1] - (c[1] - 0.03)) / 0.09, 0, 1)
        drop = 0.056 + 0.03 * np.clip(np.abs(x[:, 0]) / 0.065, 0, 1) * (1 - back) + 0.1 * back
        edge = (x[:, 2] - (top - drop)) / 0.008
        return np.clip(edge, 0, 1)

    pts, nrm = sample_surface(P, faces, n, rng, keep)
    head.roots = pts
    # snap roots to the skin under the cap
    out_p, out_n = [], []
    for p in pts:
        loc, nn, _, _ = head.bvh.find_nearest(Vector(p))
        out_p.append(np.array(loc))
        out_n.append(np.array(nn))
    return np.array(out_p), np.array(out_n)


def resample(path, n):
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    t = np.concatenate([[0], np.cumsum(seg)])
    if t[-1] <= 0:
        return np.repeat(path[:1], n, axis=0)
    u = np.linspace(0, t[-1], n)
    return np.stack([np.interp(u, t, path[:, k]) for k in range(3)], axis=1)


def skull_point(head, d, clearance):
    d = d / max(np.linalg.norm(d), 1e-9)
    hit, _, _, _ = head.bvh.ray_cast(Vector(head.c), Vector(d))
    q = (np.array(hit) if hit is not None else head.c + d * 0.09) + d * clearance
    return head.clear(q, clearance)[0]


def loose_guide(head, r, length, clearance, rng):
    """Combed off the face: over the skull to a point behind the ear (or straight back), then hanging."""
    c = head.c
    az = math.atan2(r[0], r[1] - c[1])  # 0 = straight back, +-pi = face
    ea = math.copysign(min(abs(az), math.radians(78)), r[0] if abs(r[0]) > 1e-4 else rng.random() - 0.5)
    ex = skull_point(head, np.array([math.sin(ea), math.cos(ea), -0.45]), clearance)
    pts = []
    for t in np.linspace(0, 1, 16):
        q = r + (ex - r) * t
        pts.append(skull_point(head, q - c, clearance * (0.4 + 0.6 * t)))
    pts = np.array(pts)
    pts[0] = r
    done = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    rest = max(0.02, length - done)
    out = ex - c
    out[2] = 0
    out /= max(np.linalg.norm(out), 1e-9)
    d = 0.12 * out + np.array([0, 0.04, -1.0])
    d /= np.linalg.norm(d)
    p = ex.copy()
    n = max(3, int(rest / 0.012))
    wave = rng.random() * 6.28
    for k in range(n):
        p = p + d * (rest / n)
        p = p + out * 0.0015 * math.sin(wave + k * 0.9)
        p, _ = head.clear(p, clearance + 0.004)
        pts = np.vstack([pts, p])
    return resample(pts, 22)


def grow_loose(ctx, ch, head, rng):
    h = ch["hair"]
    n_total = h.get("count", 8000)
    n_guides = max(200, n_total // 25)
    roots, nrms = scalp_roots(ctx, head, n_total + n_guides, rng)
    g_roots, g_n = roots[:n_guides], nrms[:n_guides]
    crown = head.c + np.array([0, 0.035, 0.1])
    guides = []
    L = h.get("length", 0.25)
    for r, nn in zip(g_roots, g_n):
        guides.append(loose_guide(head, r, L * (0.8 + 0.4 * rng.random()), 0.008 + 0.012 * rng.random(), rng))
    kids = children(guides, g_roots, roots[n_guides:], nrms[n_guides:], rng, clump=0.45, frizz=0.0025)
    return guides + kids


def braid_path(top, down, length, steps, width, phase):
    out = []
    for i in range(steps):
        t = i / (steps - 1)
        a = t * 7.5 * math.pi + phase
        w = width * (1 - 0.35 * t)
        side = math.sin(a) * w
        depth = math.sin(2 * a) * w * 0.45
        out.append(top + down * length * t + np.array([side, depth + 0.0, 0]))
    return np.array(out)


def grow_braid(ctx, ch, head, rng):
    h = ch["hair"]
    n_total = h.get("count", 8000)
    n_guides = max(300, n_total // 20)
    roots, nrms = scalp_roots(ctx, head, n_total + n_guides, rng)
    tie = head.c + np.array([0, 0.095, -0.045])
    tie_p, _ = head.clear(tie, 0.012)
    tie = np.array(tie_p)
    strands = []
    # pulled back, close to the head
    g_roots, g_n = roots[:n_guides], nrms[:n_guides]
    guides = []
    for r, nn in zip(g_roots, g_n):
        clearance = 0.005 + 0.006 * rng.random()
        # pulled-back hair hugs the skull on its way to the tie
        steps = 26
        pts = []
        for t in np.linspace(0, 1, steps):
            q = r + (tie - r) * t
            d = q - head.c
            d = d / max(np.linalg.norm(d), 1e-6)
            hit, hn, _, _ = head.bvh.ray_cast(Vector(head.c), Vector(d))
            if hit is not None:
                rad = np.linalg.norm(np.array(hit) - head.c)
                if pts:  # no sudden jumps out over the ears
                    rad = min(rad, np.linalg.norm(pts[-1] - head.c) + 0.0015)
                q = head.c + d * (rad + clearance * (1 + 0.6 * t))
            pts.append(q)
        path = np.array(pts)
        # resample to a fixed count so children can share shapes
        idx = np.linspace(0, len(path) - 1, 14)
        path = np.array([path[int(math.floor(i))] * (1 - (i % 1)) + path[min(len(path) - 1, int(math.floor(i)) + 1)] * (i % 1) for i in idx])
        guides.append(path)
    kids = children(guides, g_roots, roots[n_guides:], nrms[n_guides:], rng, clump=0.25, frizz=0.0006)
    strands += guides + kids
    # three-strand braid down the back, following the spine
    down = np.array([0, 0.18, -1.0])
    down /= np.linalg.norm(down)
    length = h.get("length", 0.4)
    per = max(600, n_total // 6)
    for k in range(3):
        centre = braid_path(tie, down, length, 40, 0.014, 2 * math.pi * k / 3)
        for _ in range(per):
            ang = rng.random() * 2 * math.pi
            rr = 0.0055 * math.sqrt(rng.random())
            o = np.array([math.cos(ang) * rr, math.sin(ang) * rr * 0.8, 0])
            path = centre + o * np.linspace(1, 0.7, len(centre))[:, None] + rng.normal(0, 0.0004, centre.shape)
            # keep the braid off the back
            path = np.array([head.clear(q, 0.02)[0] for q in path]) if _ % 50 == 0 else path
            strands.append(path)
    # loose tail below the tie at the end
    end = tie + down * length
    for _ in range(per):
        d = down + rng.normal(0, 0.18, 3)
        d /= np.linalg.norm(d)
        ln = 0.05 + 0.03 * rng.random()
        strands.append(np.array([end + rng.normal(0, 0.003, 3) + d * ln * t for t in np.linspace(0, 1, 6)]))
    # a sinew tie at the top and the end
    for at in (tie, end):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.009, minor_radius=0.0028, location=tuple(at))
        t = bpy.context.active_object
        t.rotation_euler = Vector(down).to_track_quat("Z", "Y").to_euler()
        t.data.materials.append(shading.fibre_material("hair_tie", (0.3, 0.23, 0.15)))
    return strands


def face_region(ctx, head):
    P = ctx["posed"]
    hv = ctx["body_vidx"]
    from clothes import share
    w = share(ctx, ("head", "jaw", "levator", "oculi", "orbic", "oris", "risorius", "special", "mass", "temporalis"))
    return P, hv, w


def beard_roots(ctx, head, n, rng, eye_c):
    P = ctx["posed"]
    from clothes import share, vertex_normals
    jaw = share(ctx, ("jaw", "oris", "head", "levator", "risorius", "special", "mass"))
    neck = share(ctx, ("neck",))
    eye_z = eye_c[:, 2].mean()
    front_y = P[ctx["body_vidx"], 1].min()
    faces = ctx["faces"]
    # lips: from the CC0 lips mask, sampled at the body UVs
    from PIL import Image
    lips_img = np.asarray(Image.open(ctx["lips_mask"]).convert("L"), dtype=np.float32) / 255.0
    H, W = lips_img.shape
    lipv = np.zeros(len(P), bool)
    for f, fu in zip(faces, ctx["face_uvs"]):
        for vi, ti in zip(f, fu):
            u, v = ctx["uvs"][ti]
            if lips_img[min(H - 1, int((1 - v) * H)), min(W - 1, int(u * W))] > 0.3:
                lipv[vi] = True
    mouth_z = P[lipv, 2].mean() if lipv.any() else eye_z - 0.07
    ok = ((jaw + neck) > 0.4) & (P[:, 2] < eye_z - 0.035) & (P[:, 2] > mouth_z - 0.1) & (~lipv) & (P[:, 1] < head.c[1] + 0.03)
    # leave the upper cheeks bare: beard line runs from the ear lobe to the mouth corner
    cheek_line = mouth_z + 0.02 + 0.03 * np.clip(np.abs(P[:, 0]) / 0.06, 0, 1)
    ok &= P[:, 2] < cheek_line
    # not under the nose tip area between nose and lip except a moustache band
    fm = [f for f in faces if sum(ok[i] for i in f) >= 3]
    pts, nrm = sample_surface(P, fm, n, rng)
    return pts, nrm, mouth_z


def grow_beard(ctx, ch, head, rng):
    b = ch["beard"]
    eye_c = ctx["eye_centres"]
    pts, nrm, mouth_z = beard_roots(ctx, head, b.get("count", 8000), rng, eye_c)
    L = b.get("length", 0.012)
    strands = []
    for p, n in zip(pts, nrm):
        down = np.array([0, 0, -1.0]) - n * np.dot([0, 0, -1.0], n)
        down /= np.linalg.norm(down) + 1e-9
        d = down * 0.75 + n * 0.55 + rng.normal(0, 0.25, 3)
        d /= np.linalg.norm(d)
        ln = L * (0.6 + 0.8 * rng.random())
        k = 4 if L < 0.02 else 7
        path = [p - n * 0.0005]
        for i in range(1, k):
            t = i / (k - 1)
            q = p + d * ln * t + np.array([0, 0, -1.0]) * ln * 0.5 * t * t
            q, _ = head.clear(q, 0.0015 + 0.003 * t)
            path.append(q)
        strands.append(np.array(path))
    return strands


def grow_brows(ctx, ch, head, rng):
    P = ctx["posed"]
    eye_c = ctx["eye_centres"]
    strands = []
    dens = ch.get("brows", {}).get("density", 1.0)
    for ec in eye_c:
        side = np.sign(ec[0])
        for _ in range(int(450 * dens)):
            t = rng.random()
            # arch from the inner to the outer end of the brow
            x = ec[0] + side * (-0.018 + 0.05 * t)
            z = ec[2] + 0.017 + 0.008 * math.sin(math.pi * min(1, t * 1.2)) + rng.normal(0, 0.0022) - 0.004 * t
            origin = Vector((x, ec[1] - 0.1, z))
            hit = head.bvh.ray_cast(origin, Vector((0, 1, 0)))
            if hit[0] is None:
                continue
            p, n = np.array(hit[0]), np.array(hit[1])
            # inner hairs point up, outer hairs sweep out
            d = np.array([side * (0.3 + 0.9 * t), 0, 0.9 - 0.6 * t]) + rng.normal(0, 0.15, 3)
            d -= n * np.dot(d, n)
            d /= np.linalg.norm(d) + 1e-9
            ln = 0.006 + 0.004 * rng.random()
            strands.append(np.array([p, p + d * ln * 0.5 + n * 0.0008, p + d * ln + n * 0.0012]))
    return strands


def grow_lashes(ctx, head, rng, R):
    """Eyelashes along the upper and lower lid margins, found where the lid skin meets the eyeball."""
    strands = []
    for ec in ctx["eye_centres"]:
        side = np.sign(ec[0])
        for upper, n, ln0 in ((True, 110, 0.0095), (False, 55, 0.0055)):
            for _ in range(n):
                u = rng.uniform(-0.82, 0.82)
                x = ec[0] + side * u * R
                root = None
                zs = np.linspace(ec[2] + R, ec[2] - 0.1 * R, 60) if upper else np.linspace(ec[2] - R, ec[2] + 0.1 * R, 60)
                for z in zs:
                    hit = head.bvh.ray_cast(Vector((x, ec[1] - 0.05, z)), Vector((0, 1, 0)))
                    dz2 = R * R - (x - ec[0]) ** 2 - (z - ec[2]) ** 2
                    ye = ec[1] - math.sqrt(dz2) if dz2 > 0 else None
                    if hit[0] is None or (ye is not None and hit[0].y > ye - 0.0004):
                        break
                    root = np.array(hit[0])
                if root is None:
                    continue
                edge = 1 - abs(u) / 0.82
                ln = ln0 * (0.55 + 0.45 * edge) * rng.uniform(0.85, 1.1)
                up = 1.0 if upper else -1.0
                d0 = np.array([side * u * 0.25, -1.0, 0.25 * up])
                d0 /= np.linalg.norm(d0)
                tip_dir = np.array([side * u * 0.35, -0.55, 1.0 * up])
                tip_dir /= np.linalg.norm(tip_dir)
                p1 = root + d0 * ln * 0.45
                p2 = p1 + (d0 + tip_dir) / 2 * ln * 0.35
                p3 = p2 + tip_dir * ln * 0.3
                strands.append(np.array([root, p1, p2, p3]))
    return strands


def scalp_tint(ctx, head, ch):
    """Colour attribute on the body: hair colour under the hair cap, so the scalp reads as covered."""
    body = bpy.data.objects["body"]
    base = ctx["base"]
    P = ctx["posed"]
    from scipy.spatial import cKDTree
    d, _ = cKDTree(head.roots).query(P)
    m = np.clip(1 - (d - 0.008) / 0.008, 0, 1).astype(np.float32)
    attr = body.data.attributes.new("scalp", "FLOAT", "POINT")
    attr.data.foreach_set("value", m)
    mat = body.data.materials[0]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    src = link.from_socket
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "scalp"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    hc = ch["hair"]["color"]
    mix.inputs[7].default_value = (hc[0] * 0.7, hc[1] * 0.7, hc[2] * 0.7, 1)
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.inputs[1].default_value = 0.97
    nt.links.new(at.outputs["Fac"], fac.inputs[0])
    nt.links.new(fac.outputs[0], mix.inputs["Factor"])
    nt.links.new(src, mix.inputs[6])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])


def grow(ctx, ch):
    rng = np.random.default_rng(11)
    head = Head(ctx)
    h = ch["hair"]
    grey = h.get("grey", 0.0)
    if h["style"] == "braid":
        strands = grow_braid(ctx, ch, head, rng)
    else:
        strands = grow_loose(ctx, ch, head, rng)
    make_curves("hair", strands, h.get("radius", 0.00024), shading.hair_material("hair_" + ch["id"], h["color"], grey))
    scalp_tint(ctx, head, ch)
    if "beard" in ch:
        b = ch["beard"]
        make_curves("beard", grow_beard(ctx, ch, head, rng), 0.0001,
                    shading.hair_material("beard_" + ch["id"], b["color"], b.get("grey", 0.0), 0.35))
    br = ch.get("brows", {})
    make_curves("lashes", grow_lashes(ctx, head, rng, ctx.get("eye_radius", 0.012)), 0.00006,
                shading.hair_material("lashes_" + ch["id"], [0.012, 0.009, 0.007], 0.0, 0.3), tip_ratio=0.3)
    make_curves("brows", grow_brows(ctx, ch, head, rng), 0.00009,
                shading.hair_material("brows_" + ch["id"], br.get("color", h["color"]), 0.0, 0.35), tip_ratio=0.5)
