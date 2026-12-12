"""Procedural materials for CPU people: skin (MakeHuman CC0 region masks), eyes, hair, hide, fibre, bone, ground."""
import os

import bpy
import numpy as np


def _nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return nt, bsdf, out


def _set(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def _noise(nt, scale, detail=6.0, rough=0.6, coord=None, dims="3D"):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    if coord is not None:
        nt.links.new(coord, n.inputs["Vector"])
    return n


def _math(nt, op, a=None, b=None, va=0.0, vb=0.0, clamp=False):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    if a is not None:
        nt.links.new(a, m.inputs[0])
    else:
        m.inputs[0].default_value = va
    if b is not None:
        nt.links.new(b, m.inputs[1])
    else:
        m.inputs[1].default_value = vb
    return m.outputs[0]


def _mix_rgb(nt, fac, a, b, blend="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    if isinstance(fac, float):
        m.inputs["Factor"].default_value = fac
    else:
        nt.links.new(fac, m.inputs["Factor"])
    for sock, v in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, (tuple, list)):
            sock.default_value = (*v[:3], 1.0)
        else:
            nt.links.new(v, sock)
    return m.outputs[2]


def _mask(nt, path, uv):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nt.links.new(uv, t.inputs["Vector"])
    return t.outputs["Color"]


def skin_material(ch, mh_data):
    s = ch["skin"]
    tone = s["tone"]
    mat = bpy.data.materials.new("skin_" + ch["id"])
    nt, bsdf, _ = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    uv = tc.outputs["UV"]
    obj = tc.outputs["Object"]
    tex = os.path.join(mh_data, "textures")
    lips = _mask(nt, os.path.join(tex, "mpfb_lips.jpg"), uv)
    nails = _mask(nt, os.path.join(tex, "mpfb_fingernails.jpg"), uv)
    toenails = _mask(nt, os.path.join(tex, "mpfb_toenails.jpg"), uv)
    ears = _mask(nt, os.path.join(tex, "mpfb_ears.jpg"), uv)
    lids = _mask(nt, os.path.join(tex, "mpfb_eyelids.jpg"), uv)
    face = _mask(nt, os.path.join(tex, "mpfb_face.jpg"), uv)

    # base tone with slow blotches and fine mottling, as real skin has
    blot = _noise(nt, 9.0, 4, 0.55, obj)
    fine = _noise(nt, 140.0, 3, 0.5, obj)
    var = _math(nt, "MULTIPLY_ADD", blot.outputs["Fac"], None, vb=0.32)
    var = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(blot.outputs["Fac"], var.inputs["Value"])
    var.inputs["From Min"].default_value = 0.3
    var.inputs["From Max"].default_value = 0.7
    var.inputs["To Min"].default_value = 0.88
    var.inputs["To Max"].default_value = 1.1
    col = _mix_rgb(nt, 1.0, tuple(tone), var.outputs[0], "MULTIPLY")
    fine_r = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(fine.outputs["Fac"], fine_r.inputs["Value"])
    fine_r.inputs["From Min"].default_value = 0.35
    fine_r.inputs["From Max"].default_value = 0.65
    fine_r.inputs["To Min"].default_value = 0.94
    fine_r.inputs["To Max"].default_value = 1.05
    col = _mix_rgb(nt, 1.0, col, fine_r.outputs[0], "MULTIPLY")
    red = tuple(np.clip(np.array(tone) * np.array([1.25, 0.72, 0.68]), 0, 1))
    redness = s.get("redness", 0.08)
    # flush on cheeks, nose and ears
    flush = _math(nt, "MULTIPLY", face, None, vb=redness * 2.2)
    flush = _math(nt, "ADD", flush, _math(nt, "MULTIPLY", ears, None, vb=0.5))
    col = _mix_rgb(nt, _math(nt, "MINIMUM", flush, None, vb=0.6), col, red)
    lip_col = tuple(np.clip(np.array(tone) * np.array([0.78, 0.5, 0.5]), 0, 1))
    col = _mix_rgb(nt, _math(nt, "MULTIPLY", lips, None, vb=0.85), col, lip_col)
    lid_col = tuple(np.clip(np.array(tone) * np.array([0.78, 0.68, 0.68]), 0, 1))
    col = _mix_rgb(nt, _math(nt, "MULTIPLY", lids, None, vb=0.5), col, lid_col)
    nail_mask = _math(nt, "MAXIMUM", nails, toenails)
    nail_col = tuple(np.clip(np.array(tone) * 1.35 + np.array([0.06, 0.03, 0.03]), 0, 1))
    col = _mix_rgb(nt, nail_mask, col, nail_col)
    if s.get("age_spots"):
        spots = _noise(nt, 55.0, 2, 0.4, obj)
        sm = nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(spots.outputs["Fac"], sm.inputs["Value"])
        sm.inputs["From Min"].default_value = 0.62
        sm.inputs["From Max"].default_value = 0.7
        sm.inputs["To Max"].default_value = s["age_spots"] * 0.5
        col = _mix_rgb(nt, sm.outputs[0], col, tuple(np.array(tone) * 0.7))
    nt.links.new(col, bsdf.inputs["Base Color"])

    _set(bsdf, "Subsurface Weight", 1.0)
    _set(bsdf, "Subsurface Radius", tuple(s.get("sss_radius", [1.0, 0.35, 0.2])))
    _set(bsdf, "Subsurface Scale", 0.0035)
    _set(bsdf, "Specular IOR Level", 0.45)
    _set(bsdf, "Coat Weight", 0.06)
    _set(bsdf, "Coat Roughness", 0.38)
    _set(bsdf, "Coat IOR", 1.45)
    _set(bsdf, "IOR", 1.4)
    rough = _math(nt, "SUBTRACT", None, _math(nt, "MULTIPLY", lips, None, vb=0.06), va=0.5)
    rough = _math(nt, "SUBTRACT", rough, _math(nt, "MULTIPLY", nail_mask, None, vb=0.25))
    rough = _math(nt, "ADD", rough, _math(nt, "MULTIPLY", fine.outputs["Fac"], None, vb=0.12))
    nt.links.new(rough, bsdf.inputs["Roughness"])

    # pores and fine lines
    pores = nt.nodes.new("ShaderNodeTexVoronoi")
    pores.inputs["Scale"].default_value = 1800.0
    nt.links.new(obj, pores.inputs["Vector"])
    lines = _noise(nt, 420.0, 8, 0.7, obj)
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.2
    b1.inputs["Distance"].default_value = 0.0004
    nt.links.new(pores.outputs["Distance"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump")
    age = ch["body"].get("age_years", 30)
    b2.inputs["Strength"].default_value = 0.08 + 0.25 * max(0, age - 35) / 30
    b2.inputs["Distance"].default_value = 0.0008
    nt.links.new(lines.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def eye_material(png):
    mat = bpy.data.materials.new("eye")
    nt, bsdf, _ = _nodes(mat)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(png, check_existing=True)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = 1.0
    hsv.inputs["Saturation"].default_value = 0.85
    nt.links.new(t.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs[0], bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.35)
    _set(bsdf, "Subsurface Weight", 0.3)
    return mat


def eyeballs(eye_v, iris_color=(0.06, 0.025, 0.01)):
    """Own eyeballs at the CC0 eye positions: procedural sclera, iris, pupil, limbal ring; clear cornea."""
    mat = bpy.data.materials.new("eyeball")
    nt, bsdf, _ = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # radial distance from the front axis (-y), in units of the eye radius (object scale = radius)
    x2 = _math(nt, "MULTIPLY", sep.outputs[0], sep.outputs[0])
    z2 = _math(nt, "MULTIPLY", sep.outputs[2], sep.outputs[2])
    r = _math(nt, "SQRT", _math(nt, "ADD", x2, z2))
    front = _math(nt, "LESS_THAN", sep.outputs[1], None, vb=0.0)
    iris = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", r, None, vb=0.47), front)
    pupil = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", r, None, vb=0.17), front)
    ring = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", r, None, vb=0.41), iris)
    fib = nt.nodes.new("ShaderNodeTexNoise")
    fib.inputs["Scale"].default_value = 40.0
    nt.links.new(tc.outputs["Object"], fib.inputs["Vector"])
    sclera = _mix_rgb(nt, fib.outputs["Fac"], (0.48, 0.42, 0.37), (0.46, 0.33, 0.29))
    # the white darkens towards the corners, where the lids shade it and vessels show
    edge = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", r, None, vb=0.55), None, vb=1.6)
    sclera = _mix_rgb(nt, _math(nt, "MINIMUM", _math(nt, "MAXIMUM", edge, None, vb=0.0), None, vb=0.6), sclera, (0.42, 0.26, 0.22))
    ir = _mix_rgb(nt, fib.outputs["Fac"], tuple(c * 0.45 for c in iris_color), tuple(min(1, c * 1.2) for c in iris_color))
    col = _mix_rgb(nt, iris, sclera, ir)
    col = _mix_rgb(nt, ring, col, (0.01, 0.006, 0.004))
    col = _mix_rgb(nt, pupil, col, (0.002, 0.002, 0.002))
    nt.links.new(col, bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.3)
    # a little light inside the white only: a wide scatter carried the white into the iris and lit it up
    _set(bsdf, "Subsurface Weight", 0.08)
    _set(bsdf, "Subsurface Scale", 0.0006)
    cm = bpy.data.materials.new("cornea")
    cnt, cb, _ = _nodes(cm)
    _set(cb, "Base Color", (1, 1, 1, 1))
    _set(cb, "Transmission Weight", 1.0)
    _set(cb, "Roughness", 0.0)
    _set(cb, "IOR", 1.376)
    centres = []
    for sgn in (1, -1):
        pts = eye_v[eye_v[:, 0] * sgn > 0]
        R = 0.5 * (pts[:, 2].max() - pts[:, 2].min())
        c = np.array([pts[:, 0].mean(), pts[:, 1].min() + R, pts[:, 2].mean()])
        centres.append(c)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=tuple(c), segments=64, ring_count=32)
        ob = bpy.context.active_object
        ob.name = "eyeball"
        ob.scale = (R * 0.975, R * 0.975, R * 0.975)
        bpy.ops.object.shade_smooth()
        ob.data.materials.append(mat)
        # cornea bulge: a sphere cap in front of the iris
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=tuple(c), segments=64, ring_count=32)
        co = bpy.context.active_object
        co.name = "cornea"
        for v in co.data.vertices:
            yy = v.co.y
            if yy < -0.6:
                v.co.y = yy - 0.1 * ((-yy - 0.6) / 0.4) ** 1.5
        co.scale = (R, R, R)
        bpy.ops.object.shade_smooth()
        co.data.materials.append(cm)
        co.visible_shadow = False
    return np.array(centres)


def add_corneas(eye_v):
    mat = bpy.data.materials.new("cornea")
    nt, bsdf, _ = _nodes(mat)
    _set(bsdf, "Base Color", (1, 1, 1, 1))
    _set(bsdf, "Transmission Weight", 1.0)
    _set(bsdf, "Roughness", 0.0)
    _set(bsdf, "IOR", 1.376)
    for sgn in (1, -1):
        pts = eye_v[eye_v[:, 0] * sgn > 0]
        c = pts.mean(axis=0)
        r = np.linalg.norm(pts - c, axis=1).max()
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.015, location=tuple(c), segments=48, ring_count=24)
        ob = bpy.context.active_object
        ob.name = "cornea"
        bpy.ops.object.shade_smooth()
        ob.data.materials.append(mat)
        ob.visible_shadow = False


def add_eyelashes(ctx):
    base = ctx["base"]
    faces = []
    for gi, name in enumerate(base["group_names"]):
        if "eyelashes" in name:
            faces += [f for f, g in zip(base["faces"], base["face_group"]) if g == gi]
    if not faces:
        return
    me = bpy.data.meshes.new("lashes")
    me.from_pydata([tuple(v) for v in ctx["posed"]], [], [tuple(f) for f in faces])
    me.update()
    ob = bpy.data.objects.new("lashes", me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("lash")
    nt, bsdf, out = _nodes(mat)
    _set(bsdf, "Base Color", (0.012, 0.009, 0.008, 1))
    _set(bsdf, "Roughness", 0.4)
    _set(bsdf, "Alpha", 0.55)
    me.materials.append(mat)
    ob.visible_shadow = False


def hair_material(name, color, grey=0.0, rough=0.42):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    try:
        h.parametrization = "MELANIN"
    except Exception:
        pass
    lum = float(np.mean(color))
    # dark hair ~ melanin 0.9+, grey/white very low; grey mixes white and dark strands
    mel = float(np.clip(1.0 - lum * 2.2, 0.05, 0.99))
    if "Melanin" in h.inputs:
        h.inputs["Melanin"].default_value = mel
    if "Melanin Redness" in h.inputs:
        h.inputs["Melanin Redness"].default_value = 0.35
    if "Random Color" in h.inputs:
        h.inputs["Random Color"].default_value = 0.15 + grey * 0.6
    if "Roughness" in h.inputs:
        h.inputs["Roughness"].default_value = rough
    if "Radial Roughness" in h.inputs:
        h.inputs["Radial Roughness"].default_value = 0.4
    if "Random Roughness" in h.inputs:
        h.inputs["Random Roughness"].default_value = 0.3
    if "Coat" in h.inputs:
        h.inputs["Coat"].default_value = 0.0
    if grey > 0:
        # salt and pepper: per-strand random picks white or pigmented
        info = nt.nodes.new("ShaderNodeHairInfo")
        h2 = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
        try:
            h2.parametrization = "MELANIN"
        except Exception:
            pass
        if "Melanin" in h2.inputs:
            h2.inputs["Melanin"].default_value = 0.02
        if "Roughness" in h2.inputs:
            h2.inputs["Roughness"].default_value = rough
        if "Random Color" in h2.inputs:
            h2.inputs["Random Color"].default_value = 0.2
        h.inputs["Melanin"].default_value = 0.85
        mix = nt.nodes.new("ShaderNodeMixShader")
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "LESS_THAN"
        gt.inputs[1].default_value = grey
        nt.links.new(info.outputs["Random"], gt.inputs[0])
        nt.links.new(gt.outputs[0], mix.inputs[0])
        nt.links.new(h.outputs[0], mix.inputs[1])
        nt.links.new(h2.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    else:
        nt.links.new(h.outputs[0], out.inputs[0])
    return mat


def hide_material(name, color, mottle=0.3, suede=0.5, scale=1.0):
    """Hand-scraped, smoked hide: uneven colour, grain, darker where handled."""
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    big = _noise(nt, 3.0 * scale, 5, 0.55, obj)
    mid = _noise(nt, 18.0 * scale, 6, 0.6, obj)
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(big.outputs["Fac"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 1.0 - mottle
    mr.inputs["To Max"].default_value = 1.0 + mottle * 0.6
    col = _mix_rgb(nt, 1.0, tuple(color), mr.outputs[0], "MULTIPLY")
    mr2 = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(mid.outputs["Fac"], mr2.inputs["Value"])
    mr2.inputs["To Min"].default_value = 0.85
    mr2.inputs["To Max"].default_value = 1.12
    col = _mix_rgb(nt, 1.0, col, mr2.outputs[0], "MULTIPLY")
    # grime in hollows (cheap ambient occlusion)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.04
    ao.samples = 8
    col = _mix_rgb(nt, 0.55, col, ao.outputs["Color"], "MULTIPLY")
    # stains from smoke, sweat and handling
    stain = _noise(nt, 7.0 * scale, 4, 0.5, obj)
    sm = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(stain.outputs["Fac"], sm.inputs["Value"])
    sm.inputs["From Min"].default_value = 0.56
    sm.inputs["From Max"].default_value = 0.66
    sm.inputs["To Max"].default_value = 0.45
    col = _mix_rgb(nt, sm.outputs[0], col, tuple(c * 0.55 for c in color))
    # worn, lighter and smoother on raised folds and edges
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pm = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(geo.outputs["Pointiness"], pm.inputs["Value"])
    pm.inputs["From Min"].default_value = 0.52
    pm.inputs["From Max"].default_value = 0.62
    pm.inputs["To Max"].default_value = 0.5
    col = _mix_rgb(nt, pm.outputs[0], col, tuple(min(1, c * 1.6) for c in color))
    nt.links.new(col, bsdf.inputs["Base Color"])
    rr = _math(nt, "SUBTRACT", None, _math(nt, "MULTIPLY", pm.outputs[0], None, vb=0.3), va=0.8)
    nt.links.new(rr, bsdf.inputs["Roughness"])
    if False:
        _set(bsdf, "Roughness", 0.78)
    _set(bsdf, "Sheen Weight", suede * 0.35)
    _set(bsdf, "Sheen Roughness", 0.6)
    _set(bsdf, "Sheen Tint", (*[min(1, c * 2.2) for c in color], 1.0))
    _set(bsdf, "Specular IOR Level", 0.35)
    grain = nt.nodes.new("ShaderNodeTexVoronoi")
    grain.inputs["Scale"].default_value = 260.0 * scale
    nt.links.new(obj, grain.inputs["Vector"])
    wr = _noise(nt, 40.0 * scale, 8, 0.65, obj)
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.25
    b1.inputs["Distance"].default_value = 0.0008
    nt.links.new(grain.outputs["Distance"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.6
    b2.inputs["Distance"].default_value = 0.003
    nt.links.new(wr.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def fibre_material(name, color):
    """Twisted plant fibre / bast cord."""
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 160.0
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(wave.outputs["Fac"], mr.inputs["Value"])
    mr.inputs["To Min"].default_value = 0.6
    mr.inputs["To Max"].default_value = 1.15
    col = _mix_rgb(nt, 1.0, tuple(color), mr.outputs[0], "MULTIPLY")
    nt.links.new(col, bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.85)
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.6
    b.inputs["Distance"].default_value = 0.002
    nt.links.new(wave.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def bone_material(name="bone_bead"):
    mat = bpy.data.materials.new(name)
    nt, bsdf, _ = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = _noise(nt, 90.0, 4, 0.5, tc.outputs["Object"])
    col = _mix_rgb(nt, n.outputs["Fac"], (0.62, 0.55, 0.42), (0.78, 0.72, 0.6))
    nt.links.new(col, bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.45)
    _set(bsdf, "Subsurface Weight", 0.15)
    return mat


def ground_material():
    mat = bpy.data.materials.new("ground")
    nt, bsdf, _ = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = _noise(nt, 0.6, 6, 0.6, tc.outputs["Object"])
    n2 = _noise(nt, 14.0, 6, 0.65, tc.outputs["Object"])
    col = _mix_rgb(nt, n.outputs["Fac"], (0.11, 0.09, 0.06), (0.12, 0.13, 0.06))
    col = _mix_rgb(nt, n2.outputs["Fac"], col, (0.16, 0.13, 0.09), "MIX")
    nt.links.new(col, bsdf.inputs["Base Color"])
    _set(bsdf, "Roughness", 0.95)
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.6
    nt.links.new(n2.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
