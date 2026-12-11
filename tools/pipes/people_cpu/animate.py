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


def bind(rig_ob, body_ob, posed, wmat, bone_names, objects):
    """Body follows the rig by its own weights; everything worn copies the nearest skin's weights."""
    mod = body_ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig_ob
    mod.use_deform_preserve_volume = True
    body_ob.modifiers.move(len(body_ob.modifiers) - 1, 0)
    tree = cKDTree(posed)
    for ob in objects:
        if ob.type == "MESH":
            co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
            d, idx = tree.query(co, k=4)
            w = 1.0 / (d + 0.004) ** 2
            W = (wmat[idx] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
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
            b = rig_ob.data.bones[bone]
            mw = ob.matrix_world.copy()
            ob.parent = rig_ob
            ob.parent_type = "BONE"
            ob.parent_bone = bone
            ob.matrix_parent_inverse = (rig_ob.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
            ob.matrix_basis = mw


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
    for i, h in enumerate(p):
        aim = Vector((h[0], h[1], top * 0.52))
        cam.location = aim + Vector(offset) + Vector((0, 0, top * 0.08))
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=frame0 + i)
        cam.keyframe_insert("rotation_euler", frame=frame0 + i)


def encode(frames_dir, out_mp4, fps=24):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                    os.path.join(frames_dir, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "18", out_mp4], check=True)
