"""Bind a built person to its rig and play recorded motion on it, one shot per action."""
import math
import os
import subprocess

import bpy
import numpy as np
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree

import glbanim
import retarget

MOTION = os.path.join(os.path.dirname(__file__), "..", "..", "..", "play", "models", "people", "motion.glb")

# the game's action names (play/index.html) and the recorded clip each one plays
ACTIONS = {
    "idle": "Idle_Loop", "walk": "Walk_Loop", "jog": "Jog_Fwd_Loop", "run": "Sprint_Loop",
    "brace": "Crouch_Idle_Loop", "crouch": "Crouch_Fwd_Loop", "cheer": "Dance_Loop", "yes": "Yes",
    "talk": "Idle_Talking_Loop", "carry": "Walk_Carry_Loop", "work": "Farm_Harvest",
    "fix": "Fixing_Kneeling", "sit": "Sitting_Idle_Loop", "power": "Spell_Simple_Idle_Loop",
    "cast": "Spell_Simple_Shoot", "arms": "Idle_FoldArms_Loop", "no": "Idle_No_Loop",
    "lantern": "Idle_Lantern_Loop", "hit": "Hit_Chest", "fall": "Death01", "getup": "LayToIdle",
    "push": "Push_Loop", "chop": "TreeChopping_Loop", "pick": "PickUp_Table", "throw": "OverhandThrow",
    "roll": "Roll", "jump": "Jump_Loop", "slide": "Slide_Loop",
}
MOVING = {"walk", "jog", "run", "crouch", "carry", "push", "slide"}


# garments that sit close to the skin and must never sink into it
TIGHT = ("top", "shirt", "jacket", "leggings", "shoe", "belt", "sash")


COVER = ("top", "shirt", "jacket", "leggings", "shoe")


def hide_covered(body_ob, objects, near=0.035, hem=0.06):
    """Remove skin that is fully inside clothes, as game characters do: in wide poses skin
    otherwise shows through where cloth stretches thin (crotch, inner thighs, armpits)."""
    me = body_ob.data
    B = np.array([body_ob.matrix_world @ v.co for v in me.vertices])
    covered = np.zeros(len(B), bool)
    for ob in objects:
        if ob.type != "MESH" or not ob.name.startswith(COVER):
            continue
        G = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
        if len(G) == 0:
            continue
        # open edges of the garment: hems, neck, cuffs; skin near them stays
        count = {}
        for poly in ob.data.polygons:
            for e in poly.edge_keys:
                count[e] = count.get(e, 0) + 1
        rim = sorted({i for e, c in count.items() if c == 1 for i in e})
        d, _ = cKDTree(G).query(B)
        ok = d < near
        if rim:
            dr, _ = cKDTree(G[rim]).query(B)
            ok &= dr > hem
        covered |= ok
    if not covered.any():
        return 0
    # hide it in the shader, not by deleting it: the clothes' shrinkwrap needs the whole body to push against,
    # and a body with holes pulls the cloth into the holes (torn-looking trousers and shirts)
    at = me.attributes.get("under_clothes") or me.attributes.new("under_clothes", "FLOAT", "POINT")
    at.data.foreach_set("value", covered.astype(np.float32))
    for slot in body_ob.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.get("hides_covered"):
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if out is None or not out.inputs["Surface"].is_linked:
            continue
        src = out.inputs["Surface"].links[0].from_socket
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_type = "GEOMETRY"
        attr.attribute_name = "under_clothes"
        cut = nt.nodes.new("ShaderNodeMath")
        cut.operation = "GREATER_THAN"
        cut.inputs[1].default_value = 0.5
        mix = nt.nodes.new("ShaderNodeMixShader")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(attr.outputs["Fac"], cut.inputs[0])
        nt.links.new(cut.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(clear.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        mat["hides_covered"] = True
    return int(covered.sum())


def bind(rig_ob, body_ob, posed, wmat, bone_names, objects):
    """Body follows the rig by its own weights; everything worn copies the nearest skin's weights."""
    mod = body_ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig_ob
    mod.use_deform_preserve_volume = True
    body_ob.modifiers.move(len(body_ob.modifiers) - 1, 0)
    tree = cKDTree(posed)
    # hands hang beside the hips at rest: a belt, pouch or legging must not pick up hand or arm
    # weights there, or it tears away when the arm lifts. Sleeved tops may follow the arm, not the hand.
    dom = np.array([bone_names[i] for i in np.argmax(wmat, axis=1)])
    hand = np.array([n.startswith(("wrist", "finger", "metacarpal")) for n in dom])
    arm = hand | np.array([n.startswith(("upperarm", "lowerarm")) for n in dom])
    trees = {"upper": (cKDTree(posed[~hand]), np.where(~hand)[0]),
             "other": (cKDTree(posed[~arm]), np.where(~arm)[0])}
    objects = list(objects)
    for ob in [o for o in objects if o.type == "CURVES" and o.name.startswith("fur")]:
        # fur on collar, cuffs and hem must ride with the neck, the forearms and the hips,
        # not with the chest: split the strands by the bone under their roots
        objects.remove(ob)
        objects += _split_by_bone(ob, trees["upper"], wmat, bone_names)
    for ob in objects:
        if ob.type == "MESH":
            co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
            if ob.name.startswith(("eye", "cornea", "Torus", "lash")):
                d, idx = tree.query(co, k=4)
            else:
                t, keep = trees["upper" if ob.name.startswith(("top", "shirt", "jacket", "fur")) else "other"]
                d, idx = t.query(co, k=6)
                idx = keep[idx]
            w = 1.0 / (d + 0.004) ** 2
            W = (wmat[idx] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
            W = _smooth_weights(ob, W, 6)
            top = np.argsort(-W, axis=1)[:, :4]
            groups = {}
            for vi in range(len(co)):
                row = W[vi, top[vi]]
                s = row.sum()
                for bi, wt in zip(top[vi], row / max(s, 1e-9)):
                    if wt > 0.01:
                        groups.setdefault(bone_names[bi], []).append((vi, float(wt)))
            for bn, pairs in groups.items():
                vg = ob.vertex_groups.get(bn) or ob.vertex_groups.new(name=bn)
                for vi, wt in pairs:
                    vg.add([vi], wt, "REPLACE")
            m = ob.modifiers.new("rig", "ARMATURE")
            m.object = rig_ob
            ob.modifiers.move(len(ob.modifiers) - 1, 0)
            for cm in [x for x in ob.modifiers if x.type in ("CLOTH", "COLLISION")]:
                ob.modifiers.remove(cm)
            if ob.name.startswith(TIGHT):
                # in deep bends (crouch, kneel) skin moves faster than cloth weights can follow and
                # pokes through: push any cloth that ends up inside the body back out to its surface
                sw = ob.modifiers.new("stay_outside", "SHRINKWRAP")
                sw.target = body_ob
                sw.wrap_method = "NEAREST_SURFACEPOINT"
                sw.wrap_mode = "OUTSIDE"  # only cloth that sank in moves
                sw.offset = 0.004 if not ob.name.startswith("shoe") else 0.002
                ob.modifiers.move(len(ob.modifiers) - 1, 1)
        elif ob.type in ("CURVES", "CURVE"):
            if ob.type == "CURVES":
                pts = np.empty(len(ob.data.points) * 3)
                ob.data.attributes["position"].data.foreach_get("vector", pts)
                c = pts.reshape(-1, 3).mean(0)
            else:
                c = np.array([sum(x) / 8 for x in zip(*[ob.matrix_world @ Vector(b) for b in ob.bound_box])])
            _, vi = tree.query(c)
            bone = bone_names[int(np.argmax(wmat[vi]))]
            if ob.name.startswith(("hair", "braid", "brow", "beard", "loose", "lash")):
                bone = "head"
            if "bone" in ob.keys():
                bone = ob["bone"]
            b = rig_ob.data.bones[bone]
            mw = ob.matrix_world.copy()
            ob.parent = rig_ob
            ob.parent_type = "BONE"
            ob.parent_bone = bone
            ob.matrix_parent_inverse = (rig_ob.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
            ob.matrix_basis = mw
    n = hide_covered(body_ob, objects)
    print("skin hidden under clothes:", n, "vertices", flush=True)


def _split_by_bone(ob, tree_keep, wmat, bone_names):
    """One curves object per bone, each holding the strands whose roots sit over that bone."""
    import hair as hairmod
    hc = ob.data
    pts = np.empty(len(hc.points) * 3, dtype=np.float32)
    hc.attributes["position"].data.foreach_get("vector", pts)
    pts = pts.reshape(-1, 3)
    M = np.array(ob.matrix_world)
    pts = pts @ M[:3, :3].T + M[:3, 3]
    sizes = [c.points_length for c in hc.curves]
    starts = np.cumsum([0] + sizes[:-1])
    rad = np.empty(len(hc.points), dtype=np.float32)
    hc.attributes["radius"].data.foreach_get("value", rad)
    tree, keep = tree_keep
    groups = {}
    for st, n in zip(starts, sizes):
        _, i = tree.query(pts[st])
        bone = bone_names[int(np.argmax(wmat[keep[i]]))]
        groups.setdefault(bone, []).append(pts[st:st + n])
    mat = hc.materials[0] if len(hc.materials) else None
    out = []
    for bone, strands in groups.items():
        o = hairmod.make_curves(f"{ob.name}_{bone}", strands, float(rad[0]), mat)
        if o is not None:
            o["bone"] = bone
            out.append(o)
    bpy.data.objects.remove(ob)
    return out


def _smooth_weights(ob, W, iters):
    """Average weights over mesh edges so cloth stretches smoothly instead of splitting."""
    e = np.empty(len(ob.data.edges) * 2, dtype=np.int64)
    ob.data.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    if len(e) == 0:
        return W
    n = len(W)
    for _ in range(iters):
        acc = np.zeros_like(W)
        cnt = np.zeros(n)
        np.add.at(acc, e[:, 0], W[e[:, 1]])
        np.add.at(acc, e[:, 1], W[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1)
        np.add.at(cnt, e[:, 1], 1)
        nb = acc / np.maximum(cnt, 1)[:, None]
        W = np.where(cnt[:, None] > 0, 0.5 * W + 0.5 * nb, W)
    return W


def clip_frames(lib, clip, fps=24):
    """Length of one play of a clip, in frames."""
    j = lib.g.j
    a = lib.anims[clip]
    t = max(j["accessors"][sm["input"]].get("max", [0])[0] for sm in a["samplers"])
    return int(t * fps) + 1


def shot_plan(lib, act, clip, fps=24, min_seconds=2.5):
    """How many times to play a clip and how long to hold its last pose, so every shot can be watched."""
    n = clip_frames(lib, clip, fps)
    if act in MOVING or "Loop" in clip:
        return max(2, -(-int(min_seconds * fps) // n)), 0
    return 1, fps // 2


def _travel_speed(P, lib):
    """Forward speed of an in-place loop: how fast the planted foot slides back under the body."""
    speeds = []
    for s in ("l", "r"):
        a = P[:, lib.j(f"ball_{s}")]
        low = a[:, 2] < a[:, 2].min() + 0.02
        v = np.diff(a[:, 1]) * 24.0
        ok = low[1:] & low[:-1]
        if ok.sum() > 2:
            speeds.append(np.median(v[ok]))
    return max(0.0, float(np.mean(speeds))) if speeds else 0.0


def play(rig_ob, lib, rt, clip, loops=1, start=1, moving=False):
    """Key the clip on the rig. Returns the last frame and the hips path (frames, 3)."""
    P, R = lib.sample(clip, 24, with_rot=True)
    if loops > 1:
        P = np.concatenate([P] + [P[1:]] * (loops - 1))
        R = np.concatenate([R] + [R[1:]] * (loops - 1))
    hr = lib.j("Head")
    _, Rrest = lib.rest()
    v = _travel_speed(P, lib) if moving else 0.0
    half = 0.5 * v * (len(P) - 1) / 24.0  # walk across the middle of the level ground
    path = []
    for f in range(len(P)):
        pts = retarget.points_from_glb(lib, P[f])
        off = np.array([0.0, half - v * f / 24.0, 0.0]) * rt.scale
        head = R[f, hr] @ Rrest[hr].T
        rt.pose(pts, root_offset=off, head_delta=head)
        rt.key(start + f)
        path.append(rt.rest["hips"] + (pts["hips"] - rt.src_hip0) * rt.scale + off)
    for fc in _fcurves(rig_ob):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return start + len(P) - 1, np.array(path)


def _fcurves(ob):
    ad = ob.animation_data
    if ad is None or ad.action is None:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def clear(rig_ob):
    rig_ob.animation_data_clear()
    for pb in rig_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def follow_camera(cam, path, frame0, top, offset=(2.2, -3.9, 0.0), lens=50, smooth=12):
    """A camera operator's follow: tracks the hips with lag, slightly above chest height."""
    cam.data.lens = lens
    p = path.copy()
    k = np.ones(smooth) / smooth
    for a in (0, 1):
        pad = np.pad(p[:, a], (smooth, smooth), mode="edge")
        p[:, a] = np.convolve(pad, k, mode="same")[smooth:-smooth]
    # aim at the hips height, slowly, so crouches, falls and rolls stay framed
    zs = np.convolve(np.pad(p[:, 2], (24, 24), mode="edge"), np.ones(24) / 24, mode="same")[24:-24]
    zs = np.clip(zs * (0.52 / 0.55), top * 0.22, top * 0.52)
    for i, h in enumerate(p):
        aim = Vector((h[0], h[1], zs[i]))
        cam.location = aim + Vector(offset) + Vector((0, 0, top * 0.08))
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=frame0 + i)
        cam.keyframe_insert("rotation_euler", frame=frame0 + i)


def encode(frames_dir, out_mp4, fps=24):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                    os.path.join(frames_dir, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "18", out_mp4], check=True)
