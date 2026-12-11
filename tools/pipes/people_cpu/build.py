"""Build one Turnwater person on CPU: MakeHuman CC0 body, rig pose, skin, eyes, hair, era I clothes, Cycles renders.

python3 build.py --char ama --mh <mpfb2 data dir> --eyes <makehuman eyes dir> --out <dir> [--samples 96] [--stage all]

Everything is made here from data: no add-on code from elsewhere is run.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import body as mhbody  # noqa: E402
import clothes  # noqa: E402
import hair as hairmod  # noqa: E402
import shading  # noqa: E402
import scene  # noqa: E402


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- body + rig

def make_mesh(name, verts, faces, face_uvs=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if face_uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        flat = [uv for fu in face_uvs for uv in fu]
        co = uvs[np.array(flat)]
        uvl.data.foreach_set("uv", co.ravel())
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def bone_point(spec, verts, joints):
    s = spec["strategy"]
    if s == "CUBE":
        return Vector(joints[spec["cube_name"]])
    if s == "VERTEX":
        return Vector(verts[spec["vertex_index"]])
    if s == "MEAN":
        return Vector(verts[np.array(spec["vertex_indices"])].mean(axis=0))
    return Vector(spec["default_position"])


def build_rig(mh_data, verts, joints):
    rig = json.load(open(os.path.join(mh_data, "rigs", "standard", "rig.default.json")))
    arm = bpy.data.armatures.new("rig")
    ob = bpy.data.objects.new("rig", arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for name, b in rig.items():
        eb = arm.edit_bones.new(name)
        eb.head = bone_point(b["head"], verts, joints)
        eb.tail = bone_point(b["tail"], verts, joints)
        if (eb.tail - eb.head).length < 1e-4:
            eb.tail = eb.head + Vector((0, 0, 0.01))
        eb.roll = b.get("roll", 0.0)
    for name, b in rig.items():
        if b.get("parent"):
            arm.edit_bones[name].parent = arm.edit_bones[b["parent"]]
            arm.edit_bones[name].use_connect = b.get("use_connect", False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def skin_to_rig(body_ob, rig_ob, mh_data):
    w = json.load(open(os.path.join(mh_data, "rigs", "standard", "weights.default.json")))["weights"]
    for bone, pairs in w.items():
        vg = body_ob.vertex_groups.new(name=bone)
        by_w = {}
        for vi, wt in pairs:
            by_w.setdefault(round(wt, 4), []).append(vi)
        for wt, vis in by_w.items():
            vg.add(vis, wt, "REPLACE")
    mod = body_ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig_ob
    return w


def set_world_rotation(rig_ob, bone, q_world):
    pb = rig_ob.pose.bones[bone]
    m = pb.matrix.copy()
    rot = (q_world.to_matrix() @ m.to_3x3()).to_4x4()
    rot.translation = m.translation
    pb.matrix = rot
    bpy.context.view_layer.update()


def aim_bone_chain(rig_ob, first, last, target_dir):
    pf, pl = rig_ob.pose.bones[first], rig_ob.pose.bones[last]
    cur = (pl.tail - pf.head).normalized()
    q = cur.rotation_difference(Vector(target_dir).normalized())
    set_world_rotation(rig_ob, first, q)


def bend(rig_ob, bone, axis, deg):
    from mathutils import Quaternion
    set_world_rotation(rig_ob, bone, Quaternion(Vector(axis).normalized(), math.radians(deg)))


def pose_natural(rig_ob, pose):
    """Relaxed standing: arms down by the sides, soft elbows, curled fingers."""
    for side, sx in (("L", 1), ("R", -1)):
        aim_bone_chain(rig_ob, f"upperarm01.{side}", f"upperarm02.{side}", (sx * pose.get("arm_out", 0.085), 0.02, -1.0))
        # elbow bends forward (towards -y) around the side axis
        el = math.radians(pose.get("elbow", 14))
        aim_bone_chain(rig_ob, f"lowerarm01.{side}", f"lowerarm02.{side}",
                       (sx * pose.get("forearm_out", 0.02), -math.sin(el), -math.cos(el)))
        # palms turn in towards the thighs
        pb = rig_ob.pose.bones[f"lowerarm01.{side}"]
        axis = (pb.tail - pb.head).normalized()
        bend(rig_ob, f"lowerarm01.{side}", axis, pose.get("forearm_twist", 55) * sx)
        # palm normal: the rest A-pose has palms down (-z); carry it through the wrist's pose rotation
        wr = rig_ob.pose.bones[f"wrist.{side}"]
        r = wr.matrix.to_3x3() @ wr.bone.matrix_local.to_3x3().inverted()
        palm = (r @ Vector((0, 0, -1))).normalized()
        for f in range(2, 6):
            for j in (1, 2, 3):
                name = f"finger{f}-{j}.{side}"
                if name not in rig_ob.pose.bones:
                    continue
                pb = rig_ob.pose.bones[name]
                d = (pb.tail - pb.head).normalized()
                ax = d.cross(palm)
                if ax.length < 1e-4:
                    continue
                bend(rig_ob, name, ax.normalized(), pose.get("curl", 12) + 8 * (j - 1) + 3 * (f - 2))


def evaluated_coords(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    return co.reshape(-1, 3)


# ---------------------------------------------------------------- eyes

def load_obj_simple(path):
    v, vt, f, ft = [], [], [], []
    for line in open(path):
        if line.startswith("v "):
            v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("vt "):
            vt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith("f "):
            a, b = [], []
            for tok in line.split()[1:]:
                p = tok.split("/")
                a.append(int(p[0]) - 1)
                b.append(int(p[1]) - 1 if len(p) > 1 and p[1] else 0)
            f.append(a)
            ft.append(b)
    return np.array(v), np.array(vt), f, ft


def fit_mhclo(mhclo_path, base_mh_verts):
    scales = {}
    refs = []
    for line in open(mhclo_path):
        p = line.split()
        if not p or p[0].startswith("#"):
            continue
        if p[0] in ("x_scale", "y_scale", "z_scale"):
            a, b, s = int(p[1]), int(p[2]), float(p[3])
            ax = "xyz".index(p[0][0])
            scales[ax] = abs(base_mh_verts[a, ax] - base_mh_verts[b, ax]) / s
        elif len(p) == 9 and p[0].isdigit():
            refs.append([float(x) for x in p])
    r = np.array(refs)
    idx = r[:, :3].astype(int)
    w = r[:, 3:6]
    off = r[:, 6:9] * np.array([scales.get(0, 1), scales.get(1, 1), scales.get(2, 1)])
    return (base_mh_verts[idx] * w[:, :, None]).sum(axis=1) + off


# ---------------------------------------------------------------- scene

GPU = False


def setup_scene(out_res, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    if GPU:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == kind]
            except Exception:
                devs = []
            if devs:
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                print("rendering on", kind, [d.name for d in devs], flush=True)
                break
        else:
            print("no GPU found, rendering on CPU", flush=True)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    # the cornea is a glass lens: with caustics on it focuses the sun onto the iris and the eyes glow
    sc.cycles.caustics_refractive = False
    sc.cycles.caustics_reflective = False
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x, sc.render.resolution_y = out_res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -1.5
    sc.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
    except Exception:
        pass
    sky.sun_elevation = math.radians(24)
    try:
        sky.sun_size = math.radians(2.5)  # a little haze softens the shadow edges
    except Exception:
        pass
    sky.sun_rotation = math.radians(200)
    try:
        sky.air_density = 1.0
        sky.dust_density = 2.5
    except Exception:
        pass
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.28
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return sc


def add_ground():
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = "ground"
    g.data.materials.append(shading.ground_material())
    return g


def add_camera(name, loc, target, lens):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = 2.8 if lens > 60 else 5.6
    ob = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.dof.focus_distance = d.length
    return ob


def add_fill_light():
    # soft bounce from the open side, like a reflector on a location shoot
    li = bpy.data.lights.new("fill", "AREA")
    li.energy = 60
    li.size = 3.0
    ob = bpy.data.objects.new("fill", li)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (2.2, -2.6, 1.6)
    ob.rotation_euler = (Vector((0, 0, 1.2)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--char", required=True)
    ap.add_argument("--mh", required=True)
    ap.add_argument("--eyes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--res", type=int, default=1100)
    ap.add_argument("--shots", default="full,face")
    ap.add_argument("--nohair", action="store_true")
    ap.add_argument("--noclothes", action="store_true")
    ap.add_argument("--blend", action="store_true")
    ap.add_argument("--plain", action="store_true", help="flat ground, no grass or hills")
    ap.add_argument("--raw", action="store_true", help="no photographic finish")
    ap.add_argument("--anim", default="", help="comma list of game actions to film, one shot each (walk,run,...)")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--max-frames", type=int, default=0, help="limit frames per shot (tests)")
    ap.add_argument("--every", type=int, default=1, help="render every n-th frame (tests)")
    ap.add_argument("--noprops", action="store_true", help="film without things held in the hands")
    ap.add_argument("--gpu", action="store_true", help="render on an NVIDIA GPU (OptiX, else CUDA)")
    ap.add_argument("--detail", type=float, default=1.0, help="hair and grass density multiplier")
    args = ap.parse_args()
    cast = json.load(open(os.path.join(HERE, "characters.json")))["cast"]
    ch = next(c for c in cast if c["id"] == args.char)
    global GPU
    GPU = args.gpu
    scene.DETAIL = args.detail
    for k in ("hair", "beard"):
        if "count" in ch.get(k, {}):
            ch[k]["count"] = int(ch[k]["count"] * args.detail)
    os.makedirs(args.out, exist_ok=True)
    reset()

    b = mhbody.build_body(args.mh, ch["body"])
    base = b["base"]
    verts = b["verts"]
    body_gi = base["group_names"].index("body")
    body_faces = [f for f, g in zip(base["faces"], base["face_group"]) if g == body_gi]
    body_fuv = [fu for fu, g in zip(base["face_uvs"], base["face_group"]) if g == body_gi]

    body_ob = make_mesh("body", verts, body_faces, body_fuv, base["uvs"])
    rig_ob = build_rig(args.mh, verts, b["joints"])
    weights = skin_to_rig(body_ob, rig_ob, args.mh)
    bpy.context.view_layer.objects.active = rig_ob
    bpy.ops.object.mode_set(mode="POSE")
    pose_natural(rig_ob, ch.get("pose", {}))
    bpy.ops.object.mode_set(mode="OBJECT")
    posed = evaluated_coords(body_ob)
    if args.anim:  # the relaxed standing pose becomes the rig's rest, so clothes made on it bind cleanly
        bpy.context.view_layer.objects.active = rig_ob
        bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.pose.armature_apply(selected=False)
        bpy.ops.object.mode_set(mode="OBJECT")

    # eyes fitted in MakeHuman space on the rest body, then carried with the head (head is not posed)
    mh_v = mhbody.apply_targets(args.mh, mhbody.apply_macros(args.mh, base["verts"], ch["body"])[0], ch["body"].get("targets"))
    if ch["body"].get("face_seed") is not None:  # the eyes must sit in the same face as the skin
        mh_v = mhbody.apply_targets(args.mh, mh_v, mhbody.face_variation(args.mh, ch["body"]["face_seed"], ch["body"].get("face_amount", 1.0)))
    eye_mh = fit_mhclo(os.path.join(args.eyes, "high-poly", "high-poly.mhclo"), mh_v)
    eye_v = mhbody.to_blender(eye_mh)
    body_v_idx = mhbody.group_vertices(base, "body")
    zmin = mhbody.to_blender(mh_v)[body_v_idx, 2].min()
    eye_v[:, 2] -= zmin
    eye_v *= b["scale"]
    _, evt, ef, eft = load_obj_simple(os.path.join(args.eyes, "high-poly", "high-poly.obj"))

    # replace the armature result with a plain posed mesh (keeps vertex order for clothes and hair)
    body_ob.modifiers.clear()
    body_ob.data.vertices.foreach_set("co", posed.ravel())
    body_ob.data.update()
    if not args.anim:
        bpy.data.objects.remove(rig_ob)
    for poly in body_ob.data.polygons:
        poly.use_smooth = True

    # rest-pose dominant bone per vertex, used by clothes to pick regions
    nverts = len(verts)
    bone_names = list(weights.keys())
    wmat = np.zeros((nverts, len(bone_names)), dtype=np.float32)
    for bi, bn in enumerate(bone_names):
        for vi, wt in weights[bn]:
            wmat[vi, bi] = wt

    ctx = {
        "posed": posed,
        "rest": verts,
        "faces": body_faces,
        "face_uvs": body_fuv,
        "uvs": base["uvs"],
        "weights": wmat,
        "bones": bone_names,
        "joints_rest": b["joints"],
        "base": base,
        "body_vidx": body_v_idx,
        "char": ch,
        "eye_centres": np.array([eye_v[eye_v[:, 0] > 0].mean(axis=0), eye_v[eye_v[:, 0] < 0].mean(axis=0)]),
        "lips_mask": os.path.join(args.mh, "textures", "mpfb_lips.jpg"),
        "eye_radius": float(0.5 * (eye_v[eye_v[:, 0] > 0][:, 2].max() - eye_v[eye_v[:, 0] > 0][:, 2].min())),
    }
    # posed joint estimate: nearest-weighted average shift is overkill; clothes use posed vertex groups instead
    body_ob.data.materials.append(shading.skin_material(ch, args.mh))
    sub = body_ob.modifiers.new("subd", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2

    before = set(bpy.data.objects.keys())
    shading.eyeballs(eye_v, tuple(ch.get("iris", [0.05, 0.022, 0.009])))

    if not args.noclothes:
        clothes.dress(ctx, ch)
    if not args.nohair:
        hairmod.grow(ctx, ch)

    worn = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    sc = setup_scene((args.res, int(args.res * 1.5)), args.samples)
    if args.anim:
        return film(args, ch, sc, rig_ob, body_ob, posed, wmat, bone_names, worn, body_v_idx)
    if args.plain:
        add_ground()
    else:
        scene.build()
    add_fill_light()
    top = posed[body_v_idx, 2].max()
    head_c = posed[body_v_idx][posed[body_v_idx, 2] > top - 0.24].mean(axis=0)
    shots = args.shots.split(",")
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out, f"{ch['id']}.blend"))
    for shot in shots:
        if shot == "full":
            sc.render.resolution_x, sc.render.resolution_y = args.res, int(args.res * 1.5)
            cam = add_camera("cam_full", (1.55, -4.6, top * 0.55 + 0.1), (0, 0, top * 0.5), 62)
        elif shot == "face":
            sc.render.resolution_x, sc.render.resolution_y = args.res, args.res
            hc = Vector(head_c) + Vector((0, 0, 0.02))
            cam = add_camera("cam_face", hc + Vector((0.42, -0.95, 0.04)), hc, 105)
        elif shot == "medium":
            sc.render.resolution_x, sc.render.resolution_y = args.res, int(args.res * 1.25)
            aim = Vector((0, 0, top * 0.78))
            cam = add_camera("cam_med", aim + Vector((0.75, -2.3, 0.05)), aim, 70)
        elif shot == "back":
            sc.render.resolution_x, sc.render.resolution_y = args.res, int(args.res * 1.5)
            cam = add_camera("cam_back", (-1.8, 4.3, top * 0.55 + 0.1), (0, 0, top * 0.5), 62)
        else:
            continue
        sc.camera = cam
        sc.render.filepath = os.path.join(args.out, f"{ch['id']}_{shot}.png")
        bpy.ops.render.render(write_still=True)
        if not args.raw:
            scene.finish(sc.render.filepath, seed=hash(shot) % 1000)
        print("wrote", sc.render.filepath, flush=True)


def film(args, ch, sc, rig_ob, body_ob, posed, wmat, bone_names, worn, body_v_idx):
    """One shot per action: the person plays the game's recorded motion clip, a camera follows."""
    import animate
    import glbanim
    import props
    import retarget
    animate.bind(rig_ob, body_ob, posed, wmat, bone_names, worn)
    lib = glbanim.Library(animate.MOTION)
    src_rest, _ = lib.rest()
    rt = retarget.Retarget(rig_ob, retarget.points_from_glb(lib, src_rest))
    top = posed[body_v_idx, 2].max()
    actions = args.anim.split(",")
    moving = [a for a in actions if a in animate.MOVING]
    tinfo = scene.build(path=(-11.0, 11.0) if moving else None)
    add_fill_light()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = args.res, int(args.res * 9 / 32) * 2 if args.res > 0 else 360
    # keep the scene loaded between frames: only the pose changes, so this saves the rebuild each frame
    sc.render.use_persistent_data = True
    if args.samples <= 16:
        # preview films: fewer light bounces, the difference is hard to see at this size
        sc.cycles.max_bounces = 4
        sc.cycles.transparent_max_bounces = 8
    sc.render.fps = args.fps
    shots = []
    held = {}
    for act in actions:
        clip = animate.ACTIONS[act]
        animate.clear(rig_ob)
        cam.animation_data_clear()
        mv = act in animate.MOVING
        loops, hold = animate.shot_plan(lib, act, clip, fps=args.fps)
        end, path = animate.play(rig_ob, lib, rt, clip, loops=loops, moving=mv)
        if hold:
            path = np.concatenate([path, np.repeat(path[-1:], hold, axis=0)])
            end += hold
        seat_ob = bpy.data.objects.get("seat")
        if act == "sit":
            # sitting needs something to sit on: a boulder just under and behind the hips
            if seat_ob is None:
                i = int(np.argmin(path[:, 2]))
                seat_ob = scene.seat(path[i, 0], path[i, 1] + 0.06, path[i, 2] - 0.11 * rt.scale)
            seat_ob.hide_render = False
        elif seat_ob is not None:
            seat_ob.hide_render = True
        # things held in the hands: axe, basket, stone, lantern
        want = props.HELD.get(act) if not args.noprops else None
        for kind, ob in held.items():
            props.show(ob, kind == want)
        if want:
            if want not in held:
                held[want] = props.make(want)
            props.show(held[want], True)
            side = props.place(want, held[want], sc, rig_ob, 1, end, tinfo, scene.height_at)
            print("holding", want, "in", side, flush=True)
        animate.follow_camera(cam, path, 1, top, offset=(2.6, -4.2, 0.0) if mv else (1.9, -3.6, 0.0),
                              lens=45 if mv else 40)
        last = end if not args.max_frames else min(end, args.max_frames)
        if args.blend:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out, f"{ch['id']}_{act}.blend"))
            continue
        d = os.path.join(args.out, f"{ch['id']}_{act}")
        os.makedirs(d, exist_ok=True)
        n = 0
        for f in range(1, last + 1, args.every):
            sc.frame_set(f)
            n += 1
            sc.render.filepath = os.path.join(d, f"{n:04d}.png")
            bpy.ops.render.render(write_still=True)
            if not args.raw:
                scene.finish(sc.render.filepath, seed=f, strength=1.0)
            print("frame", act, f, "/", last, flush=True)
        mp4 = os.path.join(args.out, f"{ch['id']}_{act}.mp4")
        animate.encode(d, mp4, fps=max(1, args.fps // args.every))
        shots.append(mp4)
        print("wrote", mp4, flush=True)
    return shots


if __name__ == "__main__":
    main()
