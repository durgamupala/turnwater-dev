"""Era I clothes modelled from the posed body: shells cut by bone regions and landmark heights, offset, bridged over
hollows, creased across the limbs, uneven hand-cut hems, thickness. Belt, pouch, sinew ties and bone beads are parts
of their own. All original; follows what real finds show (stitched hide tops and leggings, wrap shoes, fibre belts).
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import shading
import drape as clothsim

ARM = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal")
FOOT = ("foot", "toe")
HEAD = ("neck", "head", "jaw", "levator", "oculi", "orbic", "oris", "tongue", "temporalis", "risorius", "eye", "special", "mass")


# ------------------------------------------------------------------ helpers

def share(ctx, prefixes):
    idx = [i for i, b in enumerate(ctx["bones"]) if b.startswith(prefixes)]
    return ctx["weights"][:, idx].sum(axis=1)


def vertex_normals(P, faces):
    n = np.zeros_like(P)
    for f in faces:
        for k in range(1, len(f) - 1):
            a, b, c = P[f[0]], P[f[k]], P[f[k + 1]]
            fn = np.cross(b - a, c - a)
            n[f[0]] += fn
            n[f[k]] += fn
            n[f[k + 1]] += fn
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    return n / ln


def lattice_noise(p, seed=0):
    """Smooth 3D value noise in [0,1] (cheap, deterministic)."""
    p = np.asarray(p, dtype=np.float64)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)

    def h(ix, iy, iz):
        v = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
        v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((v ^ (v >> 16)) & 0xFFFF) / 65535.0

    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out


def fbm(p, octaves=3, seed=0):
    tot, amp, norm = 0, 1.0, 0
    for o in range(octaves):
        tot = tot + amp * lattice_noise(p * (2 ** o), seed + o * 17)
        norm += amp
        amp *= 0.5
    return tot / norm


class Body:
    def __init__(self, ctx):
        self.P = ctx["posed"]
        self.faces = ctx["faces"]
        self.N = vertex_normals(self.P, self.faces)
        self.bvh = BVHTree.FromPolygons([tuple(v) for v in self.P], [tuple(f) for f in self.faces])
        self.j = ctx["joints_rest"]

    def push_out(self, Q, min_off):
        out = Q.copy()
        for i, q in enumerate(Q):
            loc, nrm, _, _ = self.bvh.find_nearest(Vector(q))
            if loc is None:
                continue
            depth = (Vector(q) - loc).dot(nrm)
            if depth < min_off[i]:
                out[i] = np.array(loc + nrm * min_off[i])
        return out


def region_mesh(body, face_mask):
    faces = [f for f, m in zip(body.faces, face_mask) if m]
    used = sorted({i for f in faces for i in f})
    remap = {v: k for k, v in enumerate(used)}
    return np.array(used), [[remap[i] for i in f] for f in faces]


def keep_largest(lf, nv, min_frac=0.02):
    """Drop tiny islands left by the region cut (stray faces on fingers etc.)."""
    parent = list(range(nv))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for f in lf:
        for k in range(1, len(f)):
            ra, rb = find(f[0]), find(f[k])
            if ra != rb:
                parent[ra] = rb
    comp = [find(f[0]) for f in lf]
    counts = {}
    for c in comp:
        counts[c] = counts.get(c, 0) + 1
    big = max(counts.values())
    return [f for f, c in zip(lf, comp) if counts[c] >= big * min_frac]


def adjacency(nv, faces):
    nb = [set() for _ in range(nv)]
    edge_count = {}
    for f in faces:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            nb[a].add(b)
            nb[b].add(a)
            e = (min(a, b), max(a, b))
            edge_count[e] = edge_count.get(e, 0) + 1
    boundary = np.zeros(nv, bool)
    bnb = [set() for _ in range(nv)]
    for (a, b), c in edge_count.items():
        if c == 1:
            boundary[a] = boundary[b] = True
            bnb[a].add(b)
            bnb[b].add(a)
    return [list(s) for s in nb], boundary, [list(s) for s in bnb]


def laplace(Q, nb, lam=0.5, it=1):
    for _ in range(it):
        avg = np.array([Q[n].mean(axis=0) if n else Q[i] for i, n in enumerate(nb)])
        Q = Q + lam * (avg - Q)
    return Q


def shell(body, vmask, spec, name, material):
    if callable(vmask):  # mask on face centres (bands, ties)
        cen = np.array([body.P[f].mean(axis=0) for f in body.faces])
        fmask = vmask(cen, body.faces)
    else:
        fmask = [sum(bool(vmask[i]) for i in f) >= (len(f) if spec.get("strict") else 3) for f in body.faces]
    used, lf = region_mesh(body, fmask)
    if len(used) == 0:
        return None
    lf = keep_largest(lf, len(used), spec.get("min_island", 0.05))
    keep = sorted({i for f in lf for i in f})
    remap = {v: k for k, v in enumerate(keep)}
    lf = [[remap[i] for i in f] for f in lf]
    used = used[np.array(keep)]
    P0 = body.P[used]
    N0 = body.N[used]
    nb, boundary, bnb = adjacency(len(used), lf)
    off = np.full(len(used), spec.get("offset", 0.006))
    if "ease_fn" in spec:
        off = off + spec["ease_fn"](P0)
    Q = P0 + N0 * off[:, None]
    for _ in range(spec.get("bridge", 6)):
        Q = laplace(Q, nb, lam=0.55, it=2)
        Q = body.push_out(Q, off)
    bidx = np.where(boundary)[0]
    if len(bidx):
        for _ in range(spec.get("hem_smooth", 8)):
            avg = np.array([Q[bnb[i]].mean(axis=0) if bnb[i] else Q[i] for i in bidx])
            Q[bidx] = Q[bidx] + 0.6 * (avg - Q[bidx])
        Q = body.push_out(Q, off)
    if spec.get("loose"):
        # start loose: bridge every hollow, like leather would, before the cloth solver lets it hang
        hold = Q[bidx].copy() if len(bidx) else None
        for _ in range(spec["loose"]):
            Q = laplace(Q, nb, lam=0.6, it=3)
            if hold is not None:
                Q[bidx] = hold  # hems and necklines stay where they were cut
            Q = body.push_out(Q, off)
    if "drape" in spec:
        Q = spec["drape"](Q)
        for _ in range(3):
            Q = laplace(Q, nb, lam=0.3, it=1)
            Q = body.push_out(Q, off)
    gN = vertex_normals(Q, lf)
    axis = np.tile([0, 0, 1.0], (len(Q), 1))
    along = (Q * axis).sum(axis=1)
    seed = spec.get("seed", 1)
    coords = np.stack([along * spec.get("fold_freq", 38.0), Q[:, 0] * 7.0, Q[:, 1] * 7.0], axis=1)
    ridge = 1.0 - np.abs(2 * fbm(coords, 3, seed) - 1)
    lumps = fbm(Q * 9.0, 2, seed + 5)
    amp = np.full(len(Q), spec.get("fold_amp", 0.004))
    if "bunch_fn" in spec:
        amp = amp * (1 + spec["bunch_fn"](Q))
    disp = amp * (ridge ** 2.5) + spec.get("lump_amp", 0.003) * (lumps - 0.5)
    Q = Q + gN * disp[:, None]
    if len(bidx) and spec.get("hem_jitter", 0.004):
        jit = (fbm(Q[bidx] * 60.0, 2, seed + 9) - 0.5) * 2 * spec["hem_jitter"]
        Q[bidx, 2] += jit
    if spec.get("flare"):
        Q = spec["flare"](Q)
    Q = body.push_out(Q, off * 0.9)

    if spec.get("sim"):
        sim = spec["sim"]
        sme = bpy.data.meshes.new(name + "_sim")
        sme.from_pydata([tuple(v) for v in Q], [], [tuple(f) for f in lf])
        sme.update()
        sob = bpy.data.objects.new(name + "_sim", sme)
        bpy.context.scene.collection.objects.link(sob)
        pw = sim["pin"](Q)
        Q = clothsim.settle(sob, bpy.data.objects["body"], pw, frames=sim.get("frames", 36),
                            material=sim.get("material", clothsim.LEATHER), shrink=sim.get("shrink", 0.0))
        bpy.data.objects.remove(sob)
        Q = body.push_out(Q, off * 0.5)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in Q], [], [tuple(f) for f in lf])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = spec.get("thick", 0.0028)
    sol.offset = 1.0
    sol.use_even_offset = False
    sol.thickness_clamp = 1.0
    sol.use_rim = True
    sub = ob.modifiers.new("subd", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    me.materials.append(material)
    return ob, Q, lf, used, boundary


# ------------------------------------------------------------------ garments

def landmarks(body):
    j = body.j
    return {
        "waist": j["joint-spine-3"][2],
        "hip": j["joint-spine-4"][2],
        "neck": j["joint-neck"][2],
        "knee": j["joint-l-knee"][2],
        "ankle": j["joint-l-ankle"][2],
        "chest_y": j["joint-spine-1"][1],
    }


def near(zq, z0, w):
    return np.exp(-((zq - z0) / w) ** 2)


def dress(ctx, ch):
    body = Body(ctx)
    P = body.P
    L = landmarks(body)
    arm = share(ctx, ARM)
    upper_arm = share(ctx, ("upperarm",))
    lower_arm = share(ctx, ("lowerarm",))
    hand = share(ctx, ("wrist", "finger", "metacarpal"))
    foot = share(ctx, FOOT)
    head = share(ctx, HEAD)
    z = P[:, 2]
    hide_c = ch.get("hide", {}).get("color", [0.3, 0.2, 0.12])
    mott = ch.get("hide", {}).get("mottle", 0.3)
    hide = shading.hide_material("hide_" + ch["id"], hide_c, mott)
    hide_dark = shading.hide_material("hide_dark_" + ch["id"], [c * 0.62 for c in hide_c], mott, suede=0.3)
    top_c = ch.get("hide", {}).get("top_color")
    hide_top = shading.hide_material("hide_top_" + ch["id"], top_c, mott) if top_c else hide
    sinew = shading.fibre_material("sinew", (0.32, 0.25, 0.16))
    fibre = shading.fibre_material("fibre", (0.36, 0.3, 0.17))
    outfit = ch["outfit"]
    made = {}

    def centre_band(zc, half):
        def fn(cen, faces):
            ok = np.abs(cen[:, 2] - zc) < half
            return [bool(o) and max(arm[f].max(), hand[f].max()) < 0.2 for o, f in zip(ok, faces)]
        return fn

    if "leggings" in outfit:
        m = (z < L["waist"] + 0.015) & (z > L["ankle"] + 0.02) & (arm < 0.3) & (foot < 0.5)
        made["leggings"] = shell(body, m, {
            "offset": 0.008, "bridge": 14, "fold_amp": 0.006, "fold_freq": 30.0, "lump_amp": 0.004,
            "bunch_fn": lambda Q: 1.4 * near(Q[:, 2], L["knee"], 0.06) + 2.5 * near(Q[:, 2], L["ankle"] + 0.07, 0.06),
            "ease_fn": lambda Q: 0.009 * np.clip((L["knee"] - Q[:, 2]) / (L["knee"] - L["ankle"]), 0, 1) + 0.004 * near(Q[:, 2], L["knee"], 0.08),
            "seed": 3, "hem_jitter": 0.003,
            "loose": 40, "fold_amp": 0.0015, "lump_amp": 0.0015,
            "sim": {"pin": lambda Q: (Q[:, 2] > Q[:, 2].max() - 0.02).astype(float), "material": clothsim.SOFT_HIDE, "shrink": -0.06},
        }, "leggings", hide)
        if made["leggings"]:
            clothsim.ensure_collider(made["leggings"][0])

    def upper(sleeve, hem_drop, name, seed, extra_off=0.0):
        torso = (head < 0.15) & (foot < 0.1) & (z > L["hip"] - hem_drop) & (z < L["neck"] + 0.01)
        sh0 = body.j["joint-l-shoulder"]
        if sleeve == "none":
            straps = (z > sh0[2] - 0.035) & (np.abs(P[:, 0]) < abs(sh0[0]) - 0.01)
            arms_ok = ((arm < 0.12) & (upper_arm < 0.12)) | straps
        elif sleeve == "elbow":
            arms_ok = (hand < 0.05) & (lower_arm < 0.45)
        else:
            arms_ok = hand < 0.25
        m = torso & arms_ok
        front = P[:, 1] < L["chest_y"] - 0.02
        scoop = 0.06 if sleeve == "none" else 0.04
        m &= ~(front & (z > L["neck"] - scoop - 0.03 * (np.abs(P[:, 0]) / 0.09)) & (np.abs(P[:, 0]) < 0.1))
        m &= ~((z > L["neck"] - 0.025) & (np.abs(P[:, 0]) < 0.075))
        if sleeve == "none":
            for sx in (1, -1):
                sh = np.array([sx * abs(sh0[0]), sh0[1], sh0[2]])
                sh[0] += sx * 0.03
                m &= np.linalg.norm(P - sh, axis=1) > 0.052
        zt = L["neck"] - 0.04
        zb = L["waist"] + 0.02

        def drape(Q):
            """Cloth hangs from the front-most points instead of following every hollow."""
            Q = Q.copy()
            core = (Q[:, 2] < zt) & (Q[:, 2] > zb) & (np.abs(Q[:, 0]) < 0.1)
            if core.sum() < 20:
                return Q
            y_mid = 0.5 * (Q[core, 1].min() + Q[core, 1].max())
            fr = Q[:, 1] < y_mid - 0.02
            band = fr & (Q[:, 2] < zt) & (Q[:, 2] > zb)
            if band.sum() < 20:
                return Q
            xs = np.arange(-0.16, 0.1601, 0.01)
            ymin = np.full(len(xs), np.inf)
            zap = np.zeros(len(xs))
            for k, x0 in enumerate(xs):
                sel = band & (np.abs(Q[:, 0] - x0) < 0.006)
                if sel.any():
                    i = np.argmin(np.where(sel, Q[:, 1], np.inf))
                    ymin[k], zap[k] = Q[i, 1], Q[i, 2]
            env = np.array([np.min(ymin + 1.4 * (x0 - xs) ** 2) for x0 in xs])
            ok = np.isfinite(ymin)
            for i in np.where(fr & (Q[:, 2] < zt))[0]:
                k = int(np.clip(round((Q[i, 0] + 0.16) / 0.01), 0, len(xs) - 1))
                if not ok[k]:
                    continue
                w = float(np.clip((0.16 - abs(Q[i, 0])) / 0.04, 0, 1))  # torso only, not the arms
                if w <= 0:
                    continue
                dz = zap[k] - Q[i, 2]
                lim = env[k] + (0.22 * dz if dz > 0 else -0.9 * dz)
                Q[i, 1] = Q[i, 1] + w * (min(Q[i, 1], lim) - Q[i, 1])
            # leather tents over small bumps: lift the front towards nearby front-most points
            from scipy.spatial import cKDTree
            ft = np.where(fr & (Q[:, 2] < zt) & (Q[:, 2] > zb) & (np.abs(Q[:, 0]) < 0.15))[0]
            if len(ft) > 20:
                xz = Q[ft][:, [0, 2]]
                tree = cKDTree(xz)
                ny = Q[ft, 1].copy()
                for a, nbrs in enumerate(tree.query_ball_point(xz, 0.04)):
                    d2 = ((xz[nbrs] - xz[a]) ** 2).sum(axis=1)
                    ny[a] = min(ny[a], (Q[ft[nbrs], 1] + 7.0 * d2).min())
                Q[ft, 1] = ny
            return Q

        shz = sh0[2]
        shx = abs(sh0[0])

        def pins(Q):
            # held up at the shoulders and the neckline; the rest hangs
            top = (Q[:, 2] > shz - 0.01) & (np.abs(Q[:, 0]) < shx + 0.02)
            return top.astype(float)

        return shell(body, m, {
            "loose": 40, "sim": {"pin": pins, "material": clothsim.LEATHER, "frames": 40, "shrink": -0.04},
            "drape": drape, "thick": 0.0038,
            "offset": 0.009 + extra_off, "bridge": 12, "fold_amp": 0.0015, "fold_freq": 26.0, "lump_amp": 0.0015,
            "bunch_fn": lambda Q: 1.6 * near(Q[:, 2], L["hip"] - hem_drop + 0.05, 0.05),
            "ease_fn": lambda Q: 0.012 * np.clip((L["waist"] - Q[:, 2]) / 0.12, 0, 1) + extra_off * 0.3,
            "seed": seed, "hem_jitter": 0.005,
        }, name, hide_top)

    if "top_sleeveless" in outfit:
        made["top"] = upper("none", 0.035, "top", 5)
    if "shirt" in outfit:
        made["shirt"] = upper("elbow", 0.06, "shirt", 7)
    if "jacket_fur" in outfit:
        made["jacket"] = upper("wrist", 0.09, "jacket", 11, extra_off=0.006)

    if "wrap_shoes" in outfit:
        m = (foot > 0.25) | ((z < L["ankle"] + 0.06) & (arm < 0.2))

        def sole(Q):
            Q = Q.copy()
            low = Q[:, 2] < 0.012
            Q[low, 2] = np.maximum(Q[low, 2] * 0.3, 0.0005)
            return Q

        made["shoes"] = shell(body, m, {
            "offset": 0.009, "bridge": 40, "fold_amp": 0.003, "fold_freq": 60.0, "lump_amp": 0.005,
            "seed": 13, "hem_jitter": 0.004, "thick": 0.004, "flare": sole, "loose": 30,
            "ease_fn": lambda Q: 0.006 * np.clip((L["ankle"] - Q[:, 2]) / L["ankle"], 0, 1),
        }, "shoes", hide_dark)
        for k, zz in enumerate((L["ankle"] + 0.035, L["ankle"] + 0.008)):
            bandm = centre_band(zz, 0.0075)
            shell(body, bandm, {"offset": 0.0125, "bridge": 3, "fold_amp": 0.001, "lump_amp": 0.001, "thick": 0.0025,
                                "hem_smooth": 12, "hem_jitter": 0.0, "min_island": 0.3}, f"tie_{k}", sinew)

    def band(zc, half, off, name, mat, thick):
        m = centre_band(zc, half)
        return shell(body, m, {"offset": off, "bridge": 14, "fold_amp": 0.0012, "lump_amp": 0.0015, "thick": thick,
                               "hem_smooth": 16, "hem_jitter": 0.0015, "seed": 21, "min_island": 0.5}, name, mat)

    belt_z = L["hip"] + 0.025
    if "fibre_belt" in outfit:
        made["belt"] = band(belt_z, 0.016, 0.024, "belt", fibre, 0.006)
    if "hide_belt" in outfit:
        made["belt"] = band(belt_z, 0.018, 0.026, "belt", hide_dark, 0.004)
    if "sash" in outfit:
        made["belt"] = band(L["hip"] + 0.035, 0.035, 0.03, "sash", fibre, 0.004)
    if "pouch" in outfit:
        add_pouch(body, belt_z, hide_dark, sinew)
    if "necklace" in outfit:
        add_necklace(body, L, sinew)
    if "jacket_fur" in outfit and made.get("jacket"):
        add_fur_trim(made["jacket"])
    return made


def add_pouch(body, belt_z, mat, cord):
    x = -0.14
    hit = body.bvh.ray_cast(Vector((x, -0.6, belt_z - 0.06)), Vector((0, 1, 0)))
    loc = hit[0] if hit[0] is not None else Vector((x, -0.12, belt_z - 0.06))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=16, location=(0, 0, 0))
    ob = bpy.context.active_object
    ob.name = "pouch"
    me = ob.data
    for v in me.vertices:
        co = v.co.copy()
        t = (co.z + 1) / 2
        w = 0.04 * (1.0 - 0.45 * t ** 2)
        v.co = Vector((co.x * w, co.y * 0.018 * (1.0 - 0.3 * t), co.z * 0.045))
    ob.location = loc + Vector((0, -0.03, 0))
    ob.rotation_euler = (0, 0.25, 0.35)
    bpy.ops.object.shade_smooth()
    me.materials.append(mat)
    d = ob.modifiers.new("lumps", "DISPLACE")
    tex = bpy.data.textures.new("pouch_lumps", "CLOUDS")
    tex.noise_scale = 0.4
    d.texture = tex
    d.strength = 0.006
    s = ob.modifiers.new("subd", "SUBSURF")
    s.render_levels = 2
    bpy.ops.mesh.primitive_torus_add(major_radius=0.02, minor_radius=0.0025, location=ob.location + Vector((0, 0, 0.045)))
    t = bpy.context.active_object
    t.name = "pouch_cord"
    t.scale = (1.0, 0.55, 1.0)
    t.data.materials.append(cord)


def add_necklace(body, L, cord):
    mat = shading.bone_material()
    z0 = L["neck"] - 0.035
    n = 28
    pts = []
    ny = body.j["joint-neck"][1]
    for k in range(n):
        a = 2 * math.pi * k / n
        dirv = Vector((math.sin(a), -math.cos(a), 0))
        zz = z0 - 0.05 * max(0.0, -dirv.y) ** 2
        origin = Vector((0, ny, zz))
        hit = body.bvh.ray_cast(origin + dirv * 0.3, -dirv)
        if hit[0] is None:
            continue
        pts.append(hit[0] + hit[1] * 0.012)
    curve = bpy.data.curves.new("necklace_cord", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.0012
    sp = curve.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q.x, q.y, q.z, 1)
    sp.use_cyclic_u = True
    cob = bpy.data.objects.new("necklace_cord", curve)
    bpy.context.scene.collection.objects.link(cob)
    curve.materials.append(cord)
    rng = np.random.default_rng(4)
    for i, q in enumerate(pts):
        if q.y > ny - 0.02:
            continue
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0045 + 0.0012 * rng.random(), depth=0.01 + 0.004 * rng.random(), vertices=12, location=q)
        b = bpy.context.active_object
        nxt = pts[(i + 1) % len(pts)]
        b.rotation_euler = (nxt - q).to_track_quat("Z", "Y").to_euler()
        bev = b.modifiers.new("bev", "BEVEL")
        bev.width = 0.0012
        bev.segments = 2
        bpy.ops.object.shade_smooth()
        b.data.materials.append(mat)


def add_fur_trim(made):
    """Fur along the collar, cuffs and hem of the jacket as real hair strands."""
    import hair as hairmod
    ob, Q, lf, used, boundary = made
    nrm = vertex_normals(Q, lf)
    roots = Q[boundary]
    norms = nrm[boundary]
    rng = np.random.default_rng(7)
    strands = []
    for r, nv in zip(roots, norms):
        for _ in range(30):
            root = r + rng.normal(0, 0.005, 3) + nv * 0.003
            d = nv * 1.0 + np.array([0, 0, -0.5]) + rng.normal(0, 0.4, 3)
            d /= np.linalg.norm(d)
            length = 0.022 + 0.02 * rng.random()
            strands.append([root + d * length * t + np.array([0, 0, -0.01]) * t * t for t in np.linspace(0, 1, 5)])
    hairmod.make_curves("fur_trim", strands, 0.0005, shading.hair_material("fur", [0.2, 0.15, 0.1], 0.0, 0.45))
