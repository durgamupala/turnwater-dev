"""Things people hold: the game's own stone axe head and reed basket, plus a thrown stone and a lantern
made here. Each is placed in the hand frame by frame from the posed finger bones, so it stays in the grip."""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import glbanim

GEN = os.path.join(os.path.dirname(__file__), "..", "..", "..", "public", "models", "gen")
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "turnwater_props")

# which prop each game action holds
HELD = {"chop": "axe", "carry": "basket", "throw": "stone", "lantern": "lantern"}


def _find(name):
    """The game's model, from this repo or a copy named by PROPS_DIR."""
    for d in (GEN, os.environ.get("PROPS_DIR", "")):
        if not d:
            continue
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def load_glb(path, name):
    """LOD0 of a compressed game model as a Blender mesh in metres, z up, with its textures."""
    g = glbanim.GLB(path)
    node = g.j["nodes"][0]
    prim = g.j["meshes"][node["mesh"]]["primitives"][0]
    P = g.accessor(prim["attributes"]["POSITION"]).astype(np.float64)
    UV = g.accessor(prim["attributes"]["TEXCOORD_0"]).astype(np.float64)
    I = g.accessor(prim["indices"]).astype(np.int64).reshape(-1, 3)
    P = P * np.array(node.get("scale", [1, 1, 1])) + np.array(node.get("translation", [0, 0, 0]))
    P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], axis=1)  # glTF y up -> z up
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in P], [], [tuple(t) for t in I])
    uv = me.uv_layers.new(name="UVMap")
    loop_v = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", loop_v)
    uvs = UV[loop_v]
    uvs[:, 1] = 1.0 - uvs[:, 1]
    uv.data.foreach_set("uv", uvs.ravel())
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    me.materials.append(_glb_material(g, name))
    return bpy.data.objects.new(name, me)


def _glb_image(g, tex_index, tag):
    tex = g.j["textures"][tex_index]
    src = tex.get("source", tex.get("extensions", {}).get("EXT_texture_webp", {}).get("source"))
    im = g.j["images"][src]
    bv = g.j["bufferViews"][im["bufferView"]]
    data = g.bin[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
    os.makedirs(CACHE, exist_ok=True)
    ext = ".webp" if "webp" in im.get("mimeType", "") else ".png"
    path = os.path.join(CACHE, f"{tag}{ext}")
    with open(path, "wb") as f:
        f.write(bytes(data))
    return bpy.data.images.load(path, check_existing=True)


def _glb_material(g, name):
    m = g.j["materials"][0]
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    pbr = m.get("pbrMetallicRoughness", {})
    if "baseColorTexture" in pbr:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = _glb_image(g, pbr["baseColorTexture"]["index"], name + "_color")
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if "metallicRoughnessTexture" in pbr:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = _glb_image(g, pbr["metallicRoughnessTexture"]["index"], name + "_mr")
        t.image.colorspace_settings.name = "Non-Color"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    if "normalTexture" in m:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = _glb_image(g, m["normalTexture"]["index"], name + "_n")
        t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _wood(name="haft wood", color=(0.23, 0.15, 0.08)):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (40.0, 40.0, 3.0)  # grain runs along the length
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (color[0] * 0.6, color[1] * 0.6, color[2] * 0.6, 1)
    ramp.color_ramp.elements[1].color = (color[0] * 1.4, color[1] * 1.35, color[2] * 1.3, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.7
    return mat


def _plain(name, color, rough=0.8, emit=None, strength=0.0, transmission=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return mat


def _bm_object(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def make_axe():
    """A hafted stone axe: the game's stone head lashed into a wooden handle.
    Origin at the grip; handle along local +x, stone edge pointing along local +y, thin side along z."""
    root = _link(bpy.data.objects.new("axe", None))
    L = 0.56
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.016, radius2=0.019, depth=L)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(L / 2 - 0.09, 0, 0))  # grip 9 cm from the butt
    haft = _link(_bm_object("axe_haft", bm, _wood()))
    haft.parent = root
    path = _find("hand_axe.glb")
    if path:
        head = _link(load_glb(path, "axe_head"))
        # model: tip up (z), wide across x, thin along y; 0.17 m tall -> about 0.13 m on the haft
        s = 0.13 / 0.17
        head.matrix_basis = (Matrix.Translation((L - 0.09 - 0.05, 0.005, 0))
                             @ Matrix.Rotation(-math.pi / 2, 4, "X") @ Matrix.Scale(s, 4)
                             @ Matrix.Translation((0, 0, -0.03)))
    else:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.035, v.co.y * 0.07 + 0.06, v.co.z * 0.015))
        head = _link(_bm_object("axe_head", bm, _plain("flint", (0.12, 0.11, 0.1), 0.45)))
        head.location = (L - 0.09 - 0.05, 0, 0)
    head.parent = root
    # rawhide lashing around head and haft
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.022, radius2=0.022, depth=0.06)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(L - 0.09 - 0.05, 0.0, 0))
    lash = _link(_bm_object("axe_lashing", bm, _plain("rawhide", (0.42, 0.33, 0.22), 0.75)))
    lash.parent = root
    return root


def make_basket():
    """The game's reed basket, about 0.36 m across, origin at its centre."""
    root = _link(bpy.data.objects.new("basket", None))
    path = _find("reed_basket.glb")
    if path:
        b = _link(load_glb(path, "basket_body"))
        V = np.array([v.co for v in b.data.vertices])
        lo, hi = V.min(0), V.max(0)
        s = 0.36 / max(hi[0] - lo[0], hi[1] - lo[1])
        c = (lo + hi) / 2
        b.matrix_basis = Matrix.Scale(s, 4) @ Matrix.Translation(Vector(-c))
    else:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.15, radius2=0.21, depth=0.26)
        b = _link(_bm_object("basket_body", bm, _plain("reed", (0.45, 0.36, 0.2), 0.8)))
    b.parent = root
    return root


def make_stone():
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    rng = np.random.default_rng(7)
    for v in bm.verts:
        d = 1.0 + 0.08 * math.sin(3.1 * v.co.x + 1.3) * math.cos(2.3 * v.co.y) + 0.03 * rng.standard_normal()
        v.co = Vector((v.co.x * 0.04 * d, v.co.y * 0.033 * d, v.co.z * 0.028 * d))
    mat = bpy.data.materials.get("stone") or _plain("stone", (0.35, 0.33, 0.3), 0.85)
    return _link(_bm_object("throw_stone", bm, mat))


def make_lantern():
    """A hand lantern of wood and scraped horn with a small flame inside.
    Origin at the top of its cord loop, where the fist holds it; the body hangs below."""
    root = _link(bpy.data.objects.new("lantern", None))
    wood = _wood("lantern wood", (0.2, 0.13, 0.07))
    parts = []
    # horn panes: a six-sided column, lit from inside
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=0.068, radius2=0.068, depth=0.15)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.205))
    horn = _bm_object("lantern_horn", bm, _plain("horn", (0.85, 0.62, 0.32), 0.45,
                                                  emit=(1.0, 0.55, 0.2), strength=2.5, transmission=0.3))
    parts.append(horn)
    for z, r, h in ((-0.122, 0.082, 0.025), (-0.29, 0.085, 0.025), (-0.1, 0.05, 0.02)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r * (0.7 if z > -0.11 else 1.0),
                              depth=h)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, z))
        parts.append(_bm_object("lantern_wood", bm, wood))
    for k in range(6):  # corner posts
        a = k * math.pi / 3
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.007, radius2=0.007, depth=0.16)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0.07 * math.cos(a), 0.07 * math.sin(a), -0.205))
        parts.append(_bm_object("lantern_post", bm, wood))
    # cord loop from the lid up into the fist
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, segments=24, radius=0.045)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.045))
    cord = _bm_object("lantern_cord", bm, _plain("cord", (0.3, 0.24, 0.16), 0.9))
    cord.data.materials.clear()
    parts.append(cord)
    for p in parts:
        _link(p).parent = root
    cord.modifiers.new("thick", "SKIN")
    for v in cord.data.skin_vertices[0].data:
        v.radius = (0.004, 0.004)
    cord.data.materials.append(bpy.data.materials["cord"])
    light = bpy.data.lights.new("lantern_flame", "POINT")
    light.energy = 6.0
    light.color = (1.0, 0.6, 0.28)
    light.shadow_soft_size = 0.02
    lo = _link(bpy.data.objects.new("lantern_flame", light))
    lo.location = (0, 0, -0.21)
    lo.parent = root
    return root


def make(kind):
    return {"axe": make_axe, "basket": make_basket, "stone": make_stone, "lantern": make_lantern}[kind]()


def show(root, on):
    for ob in [root] + list(root.children_recursive):
        ob.hide_render = not on
        ob.hide_viewport = not on


# ---- placing a prop in the hand, frame by frame -------------------------------------------------

def _P(rig_ob, name, tail=False):
    pb = rig_ob.pose.bones[name]
    return np.array(rig_ob.matrix_world @ (pb.tail if tail else pb.head))


def hand_frame(rig_ob, side):
    """Grip point and axes of one hand: f wrist->knuckles, a little->index finger, n out of the palm."""
    W = _P(rig_ob, f"wrist.{side}")
    M = _P(rig_ob, f"finger3-1.{side}")
    I = _P(rig_ob, f"finger2-1.{side}")
    K = _P(rig_ob, f"finger5-1.{side}")
    T = _P(rig_ob, f"finger3-2.{side}", tail=True)  # middle fingertip side of the fist
    f = M - W
    f /= np.linalg.norm(f)
    a = I - K
    a -= f * (a @ f)
    a /= np.linalg.norm(a)
    n = np.cross(f, a)
    if (T - M) @ n < 0:  # the curled fingers point into the palm side
        n = -n
    grip = M * 0.75 + W * 0.25 + n * 0.022 + f * 0.012
    return grip, f, a, n


def _set(ob, frame, mat):
    ob.matrix_world = Matrix(mat.tolist()) if isinstance(mat, np.ndarray) else mat
    ob.keyframe_insert("location", frame=frame)
    ob.keyframe_insert("rotation_quaternion", frame=frame)


def _mat(origin, x, y, z):
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, origin
    return M


def _orth(x, y):
    x = x / np.linalg.norm(x)
    y = y - x * (y @ x)
    y /= np.linalg.norm(y)
    return x, y, np.cross(x, y)


def track(sc, rig_ob, frames):
    """Hand frames for both hands over the shot."""
    out = {"R": [], "L": []}
    for f in frames:
        sc.frame_set(f)
        for s in out:
            out[s].append(hand_frame(rig_ob, s))
    return out


def busy_hand(H, kind):
    """The hand that does the work: highest for the lantern, the one that moves most otherwise."""
    def score(s):
        g = np.array([h[0] for h in H[s]])
        if kind == "lantern":
            return g[:, 2].mean()
        return np.linalg.norm(np.diff(g, axis=0), axis=1).sum()
    return max(("R", "L"), key=score)


def place(kind, root, sc, rig_ob, first, last, tinfo=None, height_at=None):
    """Key the prop in the hand on every frame of the shot. Returns the side used."""
    root.animation_data_clear()
    root.rotation_mode = "QUATERNION"
    frames = list(range(first, last + 1))
    H = track(sc, rig_ob, frames)
    side = busy_hand(H, kind)
    if kind == "basket":
        for i, f in enumerate(frames):
            gr, gl = H["R"][i][0], H["L"][i][0]
            across = gr - gl
            mid = (gr + gl) / 2
            fwd = np.cross(np.array([0, 0, 1.0]), across)
            if fwd @ (mid - np.array(rig_ob.matrix_world @ rig_ob.pose.bones["spine03"].head)) < 0:
                fwd = -fwd
            x, y, z = _orth(across, fwd)
            if z[2] < 0:
                y, z = -y, -z
            # held against the belly by the near rim: rim at the hands, body hanging below them
            _set(root, f, Matrix(_mat(mid + y * 0.04 - z * 0.13, x, y, z).tolist()))
        return "both"
    g = H[side]
    if kind == "lantern":
        up = np.array([0, 0, 1.0])
        for i, f in enumerate(frames):
            grip = g[i][0]
            # hangs straight down from the fist, turning only about the vertical with the hand
            x = g[i][1] * np.array([1.0, 1.0, 0])
            if np.linalg.norm(x) < 1e-3:
                x = np.array([1.0, 0, 0])
            x /= np.linalg.norm(x)
            _set(root, f, Matrix(_mat(grip, x, np.cross(up, x), up).tolist()))
        return side
    if kind == "axe":
        for i, f in enumerate(frames):
            grip, fw, a, n = g[i]
            # handle runs through the fist toward the index finger, tilted a little forward
            hx = a * math.cos(0.3) + fw * math.sin(0.3)
            x, y, z = _orth(hx, fw)
            _set(root, f, Matrix(_mat(grip, x, y, z).tolist()))
        return side
    if kind == "stone":
        G = np.array([h[0] for h in g])
        fps = sc.render.fps
        V = np.gradient(G, axis=0) * fps
        speed = np.linalg.norm(V, axis=1)
        rel = int(np.argmax(speed))
        p0, v0 = G[rel], V[rel] * 1.15
        landed = None
        for i, f in enumerate(frames):
            grip, fw, a, n = g[i]
            x, y, z = _orth(fw, a)
            if i <= rel:
                pos = grip + n * 0.012
                _set(root, f, Matrix(_mat(pos, x, y, z).tolist()))
                continue
            t = (i - rel) / fps
            if landed is None:
                pos = p0 + v0 * t + np.array([0, 0, -4.9]) * t * t
                gz = height_at(tinfo, pos[0], pos[1]) + 0.025 if height_at else 0.025
                if pos[2] <= gz:
                    pos[2] = gz
                    landed = pos
            else:
                pos = landed
            spin = Matrix.Rotation(t * 9.0, 4, Vector(a.tolist()))
            M = Matrix.Translation(Vector(pos.tolist())) @ spin @ Matrix(_mat(np.zeros(3), x, y, z).tolist())
            _set(root, f, M)
        return side
    raise ValueError(kind)
