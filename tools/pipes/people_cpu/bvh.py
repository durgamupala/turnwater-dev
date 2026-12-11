"""Read a BVH motion file and give world joint positions per frame (numpy, no Blender needed).

Coordinates are converted to Blender's frame: BVH y-up, z-forward becomes z-up, character facing -y.
"""
import re
import numpy as np


def _rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    if axis == "X":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "Y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Motion:
    def __init__(self, path):
        toks = re.split(r"\s+", open(path).read().strip())
        self.names, self.parents, self.offsets, self.channels = [], [], [], []
        stack, i, ends = [], 0, {}
        while toks[i] != "MOTION":
            t = toks[i]
            if t in ("ROOT", "JOINT"):
                self.names.append(toks[i + 1])
                self.parents.append(stack[-1] if stack else -1)
                self.offsets.append(None)
                self.channels.append([])
                i += 2
            elif t == "End":
                self.names.append(self.names[stack[-1]] + "_end")
                self.parents.append(stack[-1])
                self.offsets.append(None)
                self.channels.append([])
                i += 2
            elif t == "{":
                stack.append(len(self.names) - 1)
                i += 1
            elif t == "}":
                stack.pop()
                i += 1
            elif t == "OFFSET":
                self.offsets[stack[-1]] = np.array([float(x) for x in toks[i + 1:i + 4]])
                i += 4
            elif t == "CHANNELS":
                n = int(toks[i + 1])
                self.channels[stack[-1]] = toks[i + 2:i + 2 + n]
                i += 2 + n
            else:
                i += 1
        nframes = int(toks[i + 2])
        self.frame_time = float(toks[i + 5])
        data = np.array([float(x) for x in toks[i + 6:]])
        nch = sum(len(c) for c in self.channels)
        self.data = data[: nframes * nch].reshape(nframes, nch)
        self.nframes = nframes
        self.index = {n: k for k, n in enumerate(self.names)}

    def positions(self):
        """World positions (nframes, njoints, 3) in BVH units and axes."""
        nj = len(self.names)
        out = np.zeros((self.nframes, nj, 3))
        for f in range(self.nframes):
            row, c = self.data[f], 0
            R = [None] * nj
            for j in range(nj):
                p = self.parents[j]
                loc, rot = self.offsets[j].copy(), np.eye(3)
                for ch in self.channels[j]:
                    v = row[c]
                    c += 1
                    if ch.endswith("position"):
                        loc["XYZ".index(ch[0])] = v if p < 0 else loc["XYZ".index(ch[0])]
                    else:
                        rot = rot @ _rot(ch[0], v)
                if p < 0:
                    out[f, j], R[j] = loc, rot
                else:
                    out[f, j] = out[f, p] + R[p] @ loc
                    R[j] = R[p] @ rot
        return out

    def blender_positions(self, fps=24):
        """Positions resampled to fps, converted to Blender axes, in BVH units."""
        P = self.positions()
        P = np.stack([P[..., 0], -P[..., 2], P[..., 1]], axis=-1)
        t_src = np.arange(self.nframes) * self.frame_time
        t_dst = np.arange(0, t_src[-1] + 1e-9, 1.0 / fps)
        idx = t_dst / self.frame_time
        lo = np.floor(idx).astype(int).clip(0, self.nframes - 1)
        hi = (lo + 1).clip(0, self.nframes - 1)
        w = (idx - lo)[:, None, None]
        return P[lo] * (1 - w) + P[hi] * w

    def j(self, name):
        return self.index[name]
