"""A real place to stand in: uneven ground, dry grass, stones, distant hills, soft afternoon light.
An empty plane under a perfect sky is one of the first things that makes a picture read as computer-made.
Also a photographic finish for the rendered frames: lens softness, vignette, colour fringing and film grain."""
import math

import bpy
import numpy as np
from mathutils import Vector

import shading


def _fbm2(x, y, seed, octaves=5):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x)
    amp, freq = 1.0, 1.0
    for _ in range(octaves):
        ph = rng.uniform(0, 100, 4)
        out += amp * (np.sin(x * freq * 0.9 + ph[0]) * np.cos(y * freq * 1.1 + ph[1])
                      + 0.5 * np.sin((x + y) * freq * 1.7 + ph[2]) * np.sin((x - y) * freq * 1.3 + ph[3]))
        amp *= 0.5
        freq *= 2.1
    return out


PATH = None
# grass density multiplier: 1 for CPU, 2 or more for a final GPU render
DETAIL = 1.0  # (y0, y1): a walkway along x = 0 kept level and clear, for shots where people move


def clear_dist(X, Y):
    """Distance to where people stand or walk."""
    if PATH is None:
        return np.sqrt(X ** 2 + Y ** 2)
    yc = np.clip(Y, PATH[0], PATH[1])
    return np.sqrt(X ** 2 + (Y - yc) ** 2)


def terrain(size=60.0, n=220, seed=4):
    xs = np.linspace(-size / 2, size / 2, n)
    X, Y = np.meshgrid(xs, xs)
    r = clear_dist(X, Y)
    H = 0.35 * _fbm2(X * 0.18, Y * 0.18, seed) + 0.03 * _fbm2(X * 2.5, Y * 2.5, seed + 1, 3)
    flat = np.clip((r - 1.2) / 4.0, 0, 1)  # level where the person stands
    H = H * flat + 0.012 * _fbm2(X * 4, Y * 4, seed + 2, 3) * (1 - flat)
    H -= H[n // 2, n // 2]
    V = np.stack([X.ravel(), Y.ravel(), H.ravel()], axis=1)
    F = []
    for i in range(n - 1):
        for j in range(n - 1):
            a = i * n + j
            F.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new("terrain")
    me.from_pydata([tuple(v) for v in V], [], F)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("ground", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(ground_material())
    return ob, (xs, H)


def height_at(tinfo, x, y):
    xs, H = tinfo
    n = len(xs)
    step = xs[1] - xs[0]
    fi = np.clip((y - xs[0]) / step, 0, n - 1.001)
    fj = np.clip((x - xs[0]) / step, 0, n - 1.001)
    i, j = np.floor(fi).astype(int), np.floor(fj).astype(int)
    di, dj = fi - i, fj - j
    return (H[i, j] * (1 - di) * (1 - dj) + H[i + 1, j] * di * (1 - dj)
            + H[i, j + 1] * (1 - di) * dj + H[i + 1, j + 1] * di * dj)


def ground_material():
    mat = bpy.data.materials.new("ground_real")
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    def noise(scale, detail=6, rough=0.6):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        return n

    def mix(fac, a, b):
        m = nt.nodes.new("ShaderNodeMix")
        m.data_type = "RGBA"
        if isinstance(fac, float):
            m.inputs["Factor"].default_value = fac
        else:
            nt.links.new(fac, m.inputs["Factor"])
        for k, v in ((6, a), (7, b)):
            if isinstance(v, tuple):
                m.inputs[k].default_value = v + (1,) if len(v) == 3 else v
            else:
                nt.links.new(v, m.inputs[k])
        return m.outputs[2]

    big = noise(0.35)
    mid = noise(3.0)
    fine = noise(40.0, 8, 0.7)
    grit = nt.nodes.new("ShaderNodeTexVoronoi")
    grit.inputs["Scale"].default_value = 160.0
    nt.links.new(tc.outputs["Object"], grit.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(big.outputs["Fac"], ramp.inputs["Value"])
    ramp.inputs["From Min"].default_value = 0.42
    ramp.inputs["From Max"].default_value = 0.58
    dirt = mix(mid.outputs["Fac"], (0.085, 0.066, 0.045), (0.13, 0.105, 0.075))
    dry = mix(mid.outputs["Fac"], (0.11, 0.1, 0.05), (0.16, 0.14, 0.07))
    col = mix(ramp.outputs[0], dirt, dry)
    col = mix(fine.outputs["Fac"], col, (0.07, 0.06, 0.045))
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.5
    b.inputs["Distance"].default_value = 0.01
    hsum = nt.nodes.new("ShaderNodeMath")
    hsum.operation = "ADD"
    nt.links.new(fine.outputs["Fac"], hsum.inputs[0])
    nt.links.new(grit.outputs["Distance"], hsum.inputs[1])
    nt.links.new(hsum.outputs[0], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def grass(tinfo, avoid_r=0.35, radius=7.0, n=70000, seed=9):
    """Dry grass in clumps, thinner near the feet where people walk."""
    rng = np.random.default_rng(seed)
    n = int(n * DETAIL)
    centres = rng.uniform(-radius, radius, (int(900 * DETAIL), 2))
    pts = []
    for c in centres:
        k = rng.integers(20, 120)
        p = c + rng.normal(0, rng.uniform(0.05, 0.25), (k, 2))
        pts.append(p)
    P = np.concatenate(pts)
    keep_r = np.linalg.norm(P, axis=1) < radius + (0 if PATH is None else 4.0)
    r = clear_dist(P[:, 0], P[:, 1])
    keep = keep_r & (rng.random(len(P)) < np.clip((r - avoid_r) / 1.0, 0, 1))
    P = P[keep][:n]
    strands = []
    for x, y in P:
        z0 = height_at(tinfo, x, y)
        h = rng.uniform(0.04, 0.26)
        lean = rng.normal(0, 0.35, 2)
        bend = rng.uniform(0.2, 0.9)
        seg = []
        for t in np.linspace(0, 1, 5):
            seg.append([x + lean[0] * h * t ** (1 + bend), y + lean[1] * h * t ** (1 + bend), z0 + h * t])
        strands.append(np.array(seg))
    hc = bpy.data.hair_curves.new("grass")
    sizes = [len(s) for s in strands]
    hc.add_curves(sizes)
    co = np.concatenate(strands).astype(np.float32)
    hc.position_data.foreach_set("vector", co.ravel())
    rad = np.concatenate([np.linspace(0.0011, 0.0002, len(s)) for s in strands]).astype(np.float32)
    if "radius" not in hc.attributes:
        hc.attributes.new("radius", "FLOAT", "POINT")
    hc.attributes["radius"].data.foreach_set("value", rad)
    ob = bpy.data.objects.new("grass", hc)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("grass")
    nt = mat.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED")
    info = nt.nodes.new("ShaderNodeHairInfo")
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.inputs[6].default_value = (0.16, 0.13, 0.05, 1)
    m.inputs[7].default_value = (0.09, 0.1, 0.03, 1)
    nt.links.new(info.outputs["Random"], m.inputs["Factor"])
    nt.links.new(m.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Subsurface Weight"].default_value = 0.0
    for nm in ("Transmission Weight",):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = 0.1
    ob.data.materials.append(mat)
    return ob


def stones(tinfo, n=22, seed=21):
    rng = np.random.default_rng(seed)
    mat = bpy.data.materials.new("stone")
    nt = mat.node_tree
    bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.inputs[6].default_value = (0.09, 0.085, 0.075, 1)
    m.inputs[7].default_value = (0.17, 0.155, 0.13, 1)
    nt.links.new(nz.outputs["Fac"], m.inputs["Factor"])
    nt.links.new(m.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.7
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    for k in range(n):
        ang = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.9, 14.0)
        x, y = rr * math.cos(ang), rr * math.sin(ang)
        if clear_dist(np.array(x), np.array(y)) < 0.9:
            continue
        s = rng.uniform(0.03, 0.22) * (1 + rr / 10)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1.0,
                                              location=(x, y, height_at(tinfo, x, y) + s * 0.15))
        ob = bpy.context.active_object
        ob.name = f"stone_{k}"
        ob.scale = (s * rng.uniform(0.8, 1.4), s * rng.uniform(0.8, 1.3), s * rng.uniform(0.4, 0.7))
        ob.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.28))
        tex = bpy.data.textures.new(f"st_{k}", "CLOUDS")
        tex.noise_scale = 0.55
        tex.noise_depth = 4
        d = ob.modifiers.new("disp", "DISPLACE")
        d.texture = tex
        d.texture_coords = "GLOBAL" if False else "LOCAL"
        d.strength = 0.45
        d.mid_level = 0.5
        ob.data.materials.append(mat)
        bpy.ops.object.shade_smooth()


def seat(x, y, top):
    """A flat-topped boulder to sit on, its top at height top, sunk into the ground."""
    mat = bpy.data.materials.get("stone")
    h = top + 0.15
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1.0, location=(x, y, top - h / 2))
    ob = bpy.context.active_object
    ob.name = "seat"
    ob.scale = (0.42, 0.34, h / 2)
    ob.rotation_euler = (0.06, -0.04, 0.5)
    tex = bpy.data.textures.new("seat_tex", "CLOUDS")
    tex.noise_scale = 0.45
    tex.noise_depth = 4
    d = ob.modifiers.new("disp", "DISPLACE")
    d.texture = tex
    d.texture_coords = "LOCAL"
    d.strength = 0.22
    if mat:
        ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def hills(seed=5):
    """A ring of low hills far away, softened by haze and depth of field."""
    rng = np.random.default_rng(seed)
    n_a, n_r = 240, 12
    V, F = [], []
    for i in range(n_r):
        rr = 140 + i * 30
        for j in range(n_a):
            a = 2 * math.pi * j / n_a
            h = (10 + 25 * (0.5 + 0.5 * math.sin(a * 3 + 1.3)) * (0.5 + 0.5 * math.sin(a * 7 + 0.4))
                 + rng.normal(0, 1.5)) * (i / (n_r - 1)) ** 0.7
            V.append((rr * math.cos(a), rr * math.sin(a), h - 2))
    for i in range(n_r - 1):
        for j in range(n_a):
            a, b = i * n_a + j, i * n_a + (j + 1) % n_a
            F.append((a, b, b + n_a, a + n_a))
    me = bpy.data.meshes.new("hills")
    me.from_pydata(V, [], F)
    me.update()
    ob = bpy.data.objects.new("hills", me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("hills")
    bsdf = next(nd for nd in mat.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.07, 0.075, 0.045, 1)
    bsdf.inputs["Roughness"].default_value = 0.95
    ob.data.materials.append(mat)


def build(extra=True, path=None):
    global PATH
    PATH = path
    ob, tinfo = terrain()
    if extra:
        grass(tinfo)
        stones(tinfo)
        hills()
    return tinfo


def finish(path, seed=0, strength=1.0):
    """Photographic finish on a rendered PNG: slight lens softness, colour fringing at the edges,
    vignette and film grain. Real cameras do all of these; a clean render does none."""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    im = im.filter(ImageFilter.GaussianBlur(0.45 * strength))
    a = np.asarray(im).astype(np.float32) / 255.0
    h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    rx, ry = (xx - cx) / cx, (yy - cy) / cy
    rr = np.sqrt(rx ** 2 + ry ** 2) / math.sqrt(2)
    # lateral colour fringing: red slightly larger, blue slightly smaller than green
    k = 0.0018 * strength
    out = np.empty_like(a)
    for ch, s in ((0, 1 + k), (1, 1.0), (2, 1 - k)):
        sx = np.clip(cx + (xx - cx) / s, 0, w - 1).astype(int)
        sy = np.clip(cy + (yy - cy) / s, 0, h - 1).astype(int)
        out[..., ch] = a[sy, sx, ch]
    out *= (1 - 0.22 * strength * rr ** 2.2)[..., None]
    rng = np.random.default_rng(seed)
    lum = out.mean(axis=2, keepdims=True)
    grain = rng.normal(0, 1, (h, w, 1)).astype(np.float32)
    grain = np.asarray(Image.fromarray(((grain[..., 0] * 40 + 128).clip(0, 255)).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.6))).astype(np.float32)[..., None] / 40.0 - 3.2
    out += grain * 0.012 * strength * (0.4 + 0.6 * np.sqrt(np.clip(lum, 0, 1)))
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
