"""MakeHuman CC0 base body with macro targets, read as plain data (no MPFB add-on code is run).

load_base(data_dir) -> dict with verts (N,3 in MakeHuman decimetre units, y up), faces, uvs, face_uvs, groups
build_body(data_dir, spec) -> dict with verts in metres, z up, feet on the ground, plus joints and group info

spec keys (all 0..1 unless noted): gender (0 female .. 1 male), age_years, muscle, weight,
african, asian, caucasian (shares), height_m (final standing height), proportions.
"""
import gzip
import json
import os

import numpy as np


def load_base(data_dir):
    path = os.path.join(data_dir, "3dobjs", "base.obj")
    verts, uvs, faces, face_uvs, face_group = [], [], [], [], []
    group_names, cur = [], -1
    with open(path) as fh:
        for line in fh:
            if line.startswith("v "):
                verts.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                uvs.append([float(x) for x in line.split()[1:3]])
            elif line.startswith("g "):
                name = line.split(None, 1)[1].strip()
                if name not in group_names:
                    group_names.append(name)
                cur = group_names.index(name)
            elif line.startswith("f "):
                vi, ti = [], []
                for tok in line.split()[1:]:
                    parts = tok.split("/")
                    vi.append(int(parts[0]) - 1)
                    ti.append(int(parts[1]) - 1 if len(parts) > 1 and parts[1] else -1)
                faces.append(vi)
                face_uvs.append(ti)
                face_group.append(cur)
    return {
        "verts": np.array(verts, dtype=np.float64),
        "uvs": np.array(uvs, dtype=np.float64),
        "faces": faces,
        "face_uvs": face_uvs,
        "face_group": np.array(face_group),
        "group_names": group_names,
    }


def read_target(path):
    idx, d = [], []
    with gzip.open(path, "rt") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split()
            idx.append(int(p[0]))
            d.append([float(p[1]), float(p[2]), float(p[3])])
    return np.array(idx, dtype=np.int64), np.array(d, dtype=np.float64)


def _two(v, lo, hi):
    """Weights of the two neighbouring corners of a slider part."""
    t = (v - lo) / (hi - lo)
    return 1.0 - t, t


def age_slider(years):
    # MakeHuman: slider 0 -> 1 year, 0.5 -> 25 years, 1 -> 90 years
    if years <= 25:
        return max(0.0, (years - 1.0) / 24.0 * 0.5)
    return min(1.0, 0.5 + (years - 25.0) / 65.0 * 0.5)


def macro_weights(spec):
    g = spec.get("gender", 0.5)
    gender = {"female": 1 - g, "male": g}
    a = age_slider(spec.get("age_years", 25))
    age = {"baby": 0, "child": 0, "young": 0, "old": 0}
    if a < 0.1875:
        age["baby"], age["child"] = _two(a, 0, 0.1875)
    elif a < 0.5:
        age["child"], age["young"] = _two(a, 0.1875, 0.5)
    else:
        age["young"], age["old"] = _two(a, 0.5, 1.0)

    def three(v, lo, mid, hi):
        out = {lo: 0.0, mid: 0.0, hi: 0.0}
        if v < 0.5:
            out[lo], out[mid] = _two(v, 0, 0.5)
        else:
            out[mid], out[hi] = _two(v, 0.5, 1.0)
        return out

    muscle = three(spec.get("muscle", 0.5), "minmuscle", "averagemuscle", "maxmuscle")
    weight = three(spec.get("weight", 0.5), "minweight", "averageweight", "maxweight")
    race = {k: spec.get(k, 1 / 3) for k in ("african", "asian", "caucasian")}
    s = sum(race.values()) or 1.0
    race = {k: v / s for k, v in race.items()}
    h = spec.get("height", 0.5)
    height = {"minheight": max(0.0, (0.5 - h) * 2), "maxheight": max(0.0, (h - 0.5) * 2)}
    p = spec.get("proportions", 0.5)
    prop = {"uncommonproportions": max(0.0, (0.5 - p) * 2), "idealproportions": max(0.0, (p - 0.5) * 2)}
    return gender, age, muscle, weight, race, height, prop


def apply_macros(data_dir, verts, spec):
    md = os.path.join(data_dir, "targets", "macrodetails")
    gender, age, muscle, weight, race, height, prop = macro_weights(spec)
    out = verts.copy()
    used = []

    def add(path, w):
        if w < 1e-4 or not os.path.exists(path):
            return
        idx, d = read_target(path)
        if len(idx):
            out[idx] += w * d
            used.append((os.path.basename(path), round(w, 4)))

    for gk, gw in gender.items():
        for ak, aw in age.items():
            for mk, mw in muscle.items():
                for wk, ww in weight.items():
                    base_w = gw * aw * mw * ww
                    add(os.path.join(md, f"universal-{gk}-{ak}-{mk}-{wk}.target.gz"), base_w)
                    for hk, hw in height.items():
                        add(os.path.join(md, "height", f"{gk}-{ak}-{mk}-{wk}-{hk}.target.gz"), base_w * hw)
                    for pk, pw in prop.items():
                        add(os.path.join(md, "proportions", f"{gk}-{ak}-{mk}-{wk}-{pk}.target.gz"), base_w * pw)
            for rk, rw in race.items():
                add(os.path.join(md, f"{rk}-{gk}-{ak}.target.gz"), rw * gw * aw)
    return out, used


def apply_targets(data_dir, verts, targets):
    """targets: {relative path under targets/ without .target.gz: weight}"""
    out = verts.copy()
    for rel, w in (targets or {}).items():
        path = os.path.join(data_dir, "targets", rel + ".target.gz")
        idx, d = read_target(path)
        out[idx] += w * d
    return out


def group_vertices(base, name):
    gi = base["group_names"].index(name)
    vs = set()
    for f, g in zip(base["faces"], base["face_group"]):
        if g == gi:
            vs.update(f)
    return np.array(sorted(vs), dtype=np.int64)


def to_blender(v):
    """MakeHuman decimetres, y up -> metres, z up (x stays, -z becomes y)."""
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1) * 0.1


FACE_PARTS = ("nose", "mouth", "chin", "cheek", "eyebrows", "forehead", "head", "ears", "neck")


def face_variation(data_dir, seed, amount=1.0):
    """A face of its own: small random amounts of MakeHuman's face targets, plus left/right asymmetry.
    Real faces are never the average face and never symmetric."""
    import random
    rng = random.Random(seed)
    out = {}
    for part in FACE_PARTS:
        d = os.path.join(data_dir, "targets", part)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".target.gz") and rng.random() < 0.3:
                out[part + "/" + fn[:-10]] = rng.uniform(0.05, 0.38) * amount
    d = os.path.join(data_dir, "targets", "asym")
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".target.gz") and rng.random() < 0.35:
            out["asym/" + fn[:-10]] = rng.uniform(0.1, 0.5) * amount
    return out


def build_body(data_dir, spec):
    base = load_base(data_dir)
    v, used = apply_macros(data_dir, base["verts"], spec)
    v = apply_targets(data_dir, v, spec.get("targets"))
    if spec.get("face_seed") is not None:
        v = apply_targets(data_dir, v, face_variation(data_dir, spec["face_seed"], spec.get("face_amount", 1.0)))
    vb = to_blender(v)
    body_v = group_vertices(base, "body")
    zmin = vb[body_v, 2].min()
    zmax = vb[body_v, 2].max()
    scale = spec.get("height_m", zmax - zmin) / (zmax - zmin)
    vb[:, 2] -= zmin
    vb *= scale
    joints = {}
    for name in base["group_names"]:
        if name.startswith("joint-"):
            joints[name] = vb[group_vertices(base, name)].mean(axis=0)
    return {"base": base, "verts": vb, "joints": joints, "used": used, "scale": scale}


if __name__ == "__main__":
    import sys

    data = sys.argv[1]
    spec = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    b = build_body(data, spec)
    bv = group_vertices(b["base"], "body")
    print("verts", b["verts"].shape, "body", len(bv), "targets used", len(b["used"]), "scale", round(b["scale"], 3))
    print("height", b["verts"][bv, 2].max())
