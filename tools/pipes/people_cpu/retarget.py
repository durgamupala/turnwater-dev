"""Move the MakeHuman rig with recorded human motion.

Each bone chain is aimed along the same body segment in the recording (hip to knee, elbow to wrist, ...),
and turned about that line by a side vector worked out the same way on both skeletons (knee and elbow
hinges, the hand's index-to-little-finger line, the hip and shoulder lines). Matching directions rather
than copying joint angles lets two skeletons with different rest poses and proportions share one motion.
"""
import math
import numpy as np
from mathutils import Matrix, Quaternion, Vector

# anatomical points on the MakeHuman default rig: (bone, "head"|"tail")
MH_POINTS = {
    "hips": ("spine05", "head"), "spineA": ("spine04", "head"), "spineB": ("spine02", "head"),
    "neck": ("neck01", "head"), "headbase": ("head", "head"),
}
for s, S in (("L", "L"), ("R", "R")):
    MH_POINTS.update({
        f"clav{s}": (f"clavicle.{S}", "head"), f"shoulder{s}": (f"upperarm01.{S}", "head"),
        f"elbow{s}": (f"lowerarm01.{S}", "head"), f"wrist{s}": (f"wrist.{S}", "head"),
        f"handmid{s}": (f"finger3-1.{S}", "head"), f"index{s}": (f"finger2-1.{S}", "head"),
        f"pinky{s}": (f"finger5-1.{S}", "head"),
        f"hip{s}": (f"upperleg01.{S}", "head"), f"knee{s}": (f"lowerleg01.{S}", "head"),
        f"ankle{s}": (f"foot.{S}", "head"), f"ball{s}": (f"foot.{S}", "tail"),
    })
    for f, fn in ((1, "thumb"), (2, "index"), (3, "middle"), (4, "ring"), (5, "pinky")):
        for k in (1, 2, 3):
            MH_POINTS[f"{fn}{k}{s}"] = (f"finger{f}-{k}.{S}", "head")
        MH_POINTS[f"{fn}4{s}"] = (f"finger{f}-3.{S}", "tail")

# the same points on the game's motion skeleton (glTF joint names)
Q_POINTS = {"hips": "pelvis", "spineA": "spine_01", "spineB": "spine_03", "neck": "neck_01", "headbase": "Head"}
for s, q in (("L", "l"), ("R", "r")):
    Q_POINTS.update({
        f"clav{s}": f"clavicle_{q}", f"shoulder{s}": f"upperarm_{q}", f"elbow{s}": f"lowerarm_{q}",
        f"wrist{s}": f"hand_{q}", f"handmid{s}": f"middle_01_{q}", f"index{s}": f"index_01_{q}",
        f"pinky{s}": f"pinky_01_{q}", f"hip{s}": f"thigh_{q}", f"knee{s}": f"calf_{q}",
        f"ankle{s}": f"foot_{q}", f"ball{s}": f"ball_{q}",
    })
    for fn in ("thumb", "index", "middle", "ring", "pinky"):
        for k in (1, 2, 3):
            Q_POINTS[f"{fn}{k}{s}"] = f"{fn}_0{k}_{q}"
        Q_POINTS[f"{fn}4{s}"] = f"{fn}_04_leaf_{q}"


def _n(v):
    v = np.asarray(v, float)
    l = np.linalg.norm(v)
    return v / l if l > 1e-9 else v


def _hinge(a, b, c, sign, fallback, min_sin=0.17):
    """Axis of the joint at b (a-b-c), blended to fallback as the limb straightens."""
    u, w = _n(b - a), _n(c - b)
    x = np.cross(u, w) * sign
    s = np.linalg.norm(x)
    t = np.clip(s / min_sin, 0, 1)
    return _n(_n(x) * t + _n(fallback) * (1 - t)) if s > 1e-6 else _n(fallback)


Z = np.array([0.0, 0.0, 1.0])


def _sides(P, side):
    """Side vector for each chain from a dict of points. Same rules on both skeletons."""
    hipline = _n(P["hipL"] - P["hipR"])
    shoulderline = _n(P["shoulderL"] - P["shoulderR"])
    out = {"pelvis": hipline, "spineA": _n(hipline + shoulderline), "spineB": shoulderline, "neck": shoulderline}
    for s in ("L", "R"):
        fwd = P[f"ball{s}"] - P[f"ankle{s}"]
        fwd[2] = 0
        legfall = _n(np.cross(Z, _n(fwd))) if np.linalg.norm(fwd) > 1e-6 else hipline
        knee = _hinge(P[f"hip{s}"], P[f"knee{s}"], P[f"ankle{s}"], 1.0, legfall)
        out[f"thigh{s}"] = knee
        out[f"calf{s}"] = knee
        out[f"foot{s}"] = legfall
        handline = _n(P[f"index{s}"] - P[f"pinky{s}"])
        elbow = _hinge(P[f"shoulder{s}"], P[f"elbow{s}"], P[f"wrist{s}"], -1.0, side.get(f"upper{s}", shoulderline))
        out[f"upper{s}"] = elbow
        out[f"fore{s}"] = handline
        out[f"hand{s}"] = handline
        out[f"clav{s}"] = Z
        for fn in ("thumb", "index", "middle", "ring", "pinky"):
            out[f"{fn}{s}"] = handline if fn != "thumb" else _n(np.cross(P[f"handmid{s}"] - P[f"wrist{s}"], handline))
    return out


# chain: (key, first bone to rotate, from point, to point, side key)
CHAINS = [("pelvis", "root", "hips", "spineB", "pelvis"),
          ("spineA", "spine04", "spineA", "spineB", "spineA"),
          ("spineB", "spine02", "spineB", "neck", "spineB"),
          ("neck", "neck01", "neck", "headbase", "neck")]
for s in ("L", "R"):
    CHAINS += [(f"clav{s}", f"clavicle.{s}", f"clav{s}", f"shoulder{s}", f"clav{s}"),
               (f"upper{s}", f"upperarm01.{s}", f"shoulder{s}", f"elbow{s}", f"upper{s}"),
               (f"fore{s}", f"lowerarm01.{s}", f"elbow{s}", f"wrist{s}", f"fore{s}"),
               (f"hand{s}", f"wrist.{s}", f"wrist{s}", f"handmid{s}", f"hand{s}"),
               (f"thigh{s}", f"upperleg01.{s}", f"hip{s}", f"knee{s}", f"thigh{s}"),
               (f"calf{s}", f"lowerleg01.{s}", f"knee{s}", f"ankle{s}", f"calf{s}"),
               (f"foot{s}", f"foot.{s}", f"ankle{s}", f"ball{s}", f"foot{s}")]
    for f, fn in ((1, "thumb"), (2, "index"), (3, "middle"), (4, "ring"), (5, "pinky")):
        for k in (1, 2, 3):
            CHAINS.append((f"{fn}{k}{s}", f"finger{f}-{k}.{s}", f"{fn}{k}{s}", f"{fn}{k + 1}{s}", f"{fn}{s}"))


def _basis(d, side):
    y = _n(d)
    x = _n(side - np.dot(side, y) * y)
    if np.linalg.norm(x) < 1e-6:
        x = _n(np.cross(y, Z)) if abs(y[2]) < 0.99 else np.array([1.0, 0, 0])
    z = np.cross(x, y)
    return np.stack([x, y, z], axis=1)


def rig_rest_points(rig_ob):
    P = {}
    for k, (b, end) in MH_POINTS.items():
        bone = rig_ob.data.bones.get(b)
        if bone is None:
            continue
        P[k] = np.array(bone.head_local if end == "head" else bone.tail_local)
    return P


class Retarget:
    def __init__(self, rig_ob, src_rest_points):
        self.rig = rig_ob
        self.rest = rig_rest_points(rig_ob)
        self.chains = [c for c in CHAINS if c[2] in self.rest and c[3] in self.rest and c[1] in rig_ob.pose.bones]
        rs = _sides(self.rest, {})
        self.rest_basis = {c[0]: _basis(self.rest[c[3]] - self.rest[c[2]], rs[c[4]]) for c in self.chains}
        self.by_bone = {c[1]: c for c in self.chains}
        # proportions: legs set the scale of travel and hip height
        leg = lambda P: np.linalg.norm(P["hipL"] - P["kneeL"]) + np.linalg.norm(P["kneeL"] - P["ankleL"])
        self.scale = leg(self.rest) / leg(src_rest_points)
        self.src_hip0 = src_rest_points["hips"].copy()
        # how far each joint sits above the ground when that part of the body rests on it:
        # the feet's own standing heights, and a flesh thickness for the rest
        flesh = {"knee": 0.055, "hips": 0.10, "wrist": 0.03, "handmid": 0.02, "elbow": 0.04,
                 "shoulder": 0.07, "spineA": 0.11, "spineB": 0.12, "headbase": 0.10}

        def clear(pts):
            c = {}
            for s in ("L", "R"):
                c[f"ankle{s}"] = pts[f"ankle{s}"][2]
                c[f"ball{s}"] = pts[f"ball{s}"][2]
            for k, t in flesh.items():
                for name in ((k,) if k in pts else (k + "L", k + "R")):
                    if name in pts:
                        c[name] = t
            return c
        # standing on both feet both gaps are 0, so the standing pose is unchanged
        self.src_clear = clear(src_rest_points)
        self.rig_clear = clear(self.rest)
        self.prev_side = {}
        order, seen = [], set()

        def visit(b):
            if b.name in seen:
                return
            if b.parent:
                visit(b.parent)
            seen.add(b.name)
            order.append(b)
        for b in rig_ob.data.bones:
            visit(b)
        self.order = order

    def pose(self, P, root_offset=(0, 0, 0), head_delta=None):
        """Set the rig to the recorded pose P (dict of points); returns nothing, keys are set by key()."""
        sides = _sides(P, self.prev_side)
        self.prev_side = {k: v for k, v in sides.items() if k.startswith("upper")}
        D = {}
        for b in self.order:
            dpar = D[b.parent.name] if b.parent else np.eye(3)
            c = self.by_bone.get(b.name)
            if b.name == "head" and head_delta is not None:
                D[b.name] = head_delta
                continue
            if c is None:
                D[b.name] = dpar
                continue
            key, _, a, z, sk = c
            new = _basis(P[z] - P[a], sides[sk])
            D[b.name] = new @ self.rest_basis[key].T
        for b in self.order:
            pb = self.rig.pose.bones[b.name]
            Rb = np.array(b.matrix_local.to_3x3())
            dpar = D[b.parent.name] if b.parent else np.eye(3)
            L = Rb.T @ dpar.T @ D[b.name] @ Rb
            pb.rotation_mode = "QUATERNION"
            q = Matrix(L.tolist()).to_quaternion()
            if pb.rotation_quaternion.dot(q) < 0:
                q.negate()
            pb.rotation_quaternion = q
            if not b.parent:
                rest_head = np.array(b.head_local)
                want = self.rest["hips"] + (P["hips"] - self.src_hip0) * self.scale + np.asarray(root_offset)
                # the root bone's head is not at the hips: move it so that the hips land where wanted
                hips_now = rest_head + D[b.name] @ (self.rest["hips"] - rest_head)
                head = rest_head + (want - hips_now)
                # keep the feet on the ground the way the recording does: limbs of other lengths
                # would otherwise sink the feet into the ground or lift them off it
                # (and in rolls, slides and falls, the back, hips, knees or hands that touch it)
                posed = self._posed_points(D, head)
                gap_src = min(P[k][2] - c for k, c in self.src_clear.items())
                gap_rig = min(posed[k][2] - c for k, c in self.rig_clear.items())
                head[2] += gap_src * self.scale - gap_rig
                loc = Rb.T @ (head - rest_head)
                pb.location = Vector(loc.tolist())

    def _posed_points(self, D, root_head):
        """The anatomical points of the rig posed by the world deltas D, root head at root_head."""
        heads = {}
        for b in self.order:
            if b.parent is None:
                heads[b.name] = root_head
            else:
                p = b.parent
                heads[b.name] = heads[p.name] + D[p.name] @ (np.array(b.head_local) - np.array(p.head_local))
        out = {}
        for k in self.rig_clear:
            bn, end = MH_POINTS[k]
            h = heads[bn]
            if end == "tail":
                b = self.rig.data.bones[bn]
                h = h + D[bn] @ (np.array(b.tail_local) - np.array(b.head_local))
            out[k] = h
        return out

    def key(self, frame):
        for pb in self.rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        self.rig.pose.bones[self.order[0].name].keyframe_insert("location", frame=frame)


def points_from_glb(lib, P_frame):
    return {k: P_frame[lib.j(v)] for k, v in Q_POINTS.items() if v in lib.names}
