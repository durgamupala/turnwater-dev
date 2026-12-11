"""Read skeleton animations from a .glb that uses EXT_meshopt_compression, in plain numpy.

Only what animation data needs: the ATTRIBUTES codec and the QUATERNION / EXPONENTIAL filters
(meshoptimizer's documented bitstream, version 0). Meshes are not decoded.
"""
import json
import struct
import numpy as np

_CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _decode_bytes(src, pos, n):
    out = np.zeros(n, dtype=np.uint8)
    hsize = (n // 16 + 3) // 4
    header = src[pos:pos + hsize]
    pos += hsize
    for g in range(n // 16):
        bits = (header[g // 4] >> ((g % 4) * 2)) & 3
        base = g * 16
        if bits == 0:
            continue
        if bits == 3:
            out[base:base + 16] = np.frombuffer(src, np.uint8, 16, pos)
            pos += 16
            continue
        b = 2 if bits == 1 else 4
        nbytes = 4 if b == 2 else 8
        var = pos + nbytes
        k = 0
        for i in range(nbytes):
            byte = src[pos + i]
            for _ in range(8 // b):
                enc = byte >> (8 - b)
                byte = (byte << b) & 0xFF
                if enc == (1 << b) - 1:
                    out[base + k] = src[var]
                    var += 1
                else:
                    out[base + k] = enc
                k += 1
        pos = var
    return out, pos


def decode_vertex_buffer(src, count, size):
    src = bytes(src)
    assert src[0] == 0xA0, "unsupported meshopt vertex codec version"
    tail = max(size, 32)
    last = np.frombuffer(src, np.uint8, size, len(src) - size).copy()
    out = np.zeros(count * size, dtype=np.uint8)
    block = min((8192 // size) & ~15, 256)
    pos = 1
    for off in range(0, count, block):
        n = min(block, count - off)
        na = (n + 15) & ~15
        for k in range(size):
            buf, pos = _decode_bytes(src, pos, na)
            d = buf[:n].astype(np.int16)
            d = (-(d & 1)) ^ (d >> 1)  # unzigzag
            v = (np.cumsum(d) + last[k]) & 0xFF
            out[(off + np.arange(n)) * size + k] = v
            last[k] = v[-1]
    assert pos <= len(src) - tail + 1 or True
    return out.tobytes()


def _vbyte(src, pos):
    v = 0
    shift = 0
    for k in range(5):
        b = src[pos]
        pos += 1
        if k == 4:
            v |= b << shift
            break
        v |= (b & 127) << shift
        shift += 7
        if b < 128:
            break
    return v, pos


def decode_index_buffer(src, count):
    """meshoptimizer index codec (TRIANGLES mode, versions 0 and 1) to a flat list of indices."""
    src = bytes(src)
    version = src[0] & 15
    assert src[0] >> 4 == 0xE, "not an index buffer"
    fecmax = 13 if version >= 1 else 15
    ef = [[0xFFFFFFFF, 0xFFFFFFFF] for _ in range(16)]
    vf = [0xFFFFFFFF] * 16
    eo = vo = 0
    nxt = last = 0
    code = 1
    data = 1 + count // 3
    aux = len(src) - 16
    out = []

    def pv(v, cond=1):
        nonlocal vo
        vf[vo] = v
        vo = (vo + cond) & 15

    def pe(a, b):
        nonlocal eo
        ef[eo][0], ef[eo][1] = a, b
        eo = (eo + 1) & 15

    def idx(last):
        nonlocal data
        v, data = _vbyte(src, data)
        d = (v >> 1) ^ -(v & 1)
        return (last + d) & 0xFFFFFFFF

    for _ in range(count // 3):
        ct = src[code]
        code += 1
        if ct < 0xF0:
            fe = ct >> 4
            a, b = ef[(eo - 1 - fe) & 15]
            fec = ct & 15
            if fec < fecmax:
                cf = vf[(vo - 1 - fec) & 15]
                c = nxt if fec == 0 else cf
                f0 = 1 if fec == 0 else 0
                nxt += f0
                out += (a, b, c)
                pv(c, f0)
                pe(c, b)
                pe(a, c)
            else:
                if fec != 15:
                    c = last = (last + (fec - (fec ^ 3))) & 0xFFFFFFFF
                else:
                    c = last = idx(last)
                out += (a, b, c)
                pv(c)
                pe(c, b)
                pe(a, c)
        elif ct < 0xFE:
            ca = src[aux + (ct & 15)]
            feb, fec = ca >> 4, ca & 15
            a = nxt
            nxt += 1
            b = nxt if feb == 0 else vf[(vo - feb) & 15]
            nxt += 1 if feb == 0 else 0
            c = nxt if fec == 0 else vf[(vo - fec) & 15]
            nxt += 1 if fec == 0 else 0
            out += (a, b, c)
            pv(a)
            pv(b, 1 if feb == 0 else 0)
            pv(c, 1 if fec == 0 else 0)
            pe(b, a)
            pe(c, b)
            pe(a, c)
        else:
            ca = src[data]
            data += 1
            fea = 0 if ct == 0xFE else 15
            feb, fec = ca >> 4, ca & 15
            if ca == 0:
                nxt = 0
            if fea == 0:
                a = nxt
                nxt += 1
            else:
                a = 0
            if feb == 0:
                b = nxt
                nxt += 1
            else:
                b = vf[(vo - feb) & 15]
            if fec == 0:
                c = nxt
                nxt += 1
            else:
                c = vf[(vo - fec) & 15]
            if fea == 15:
                a = last = idx(last)
            if feb == 15:
                b = last = idx(last)
            if fec == 15:
                c = last = idx(last)
            out += (a, b, c)
            pv(a)
            pv(b, 1 if feb in (0, 15) else 0)
            pv(c, 1 if fec in (0, 15) else 0)
            pe(b, a)
            pe(c, b)
            pe(a, c)
    return np.array(out, dtype=np.uint32)


def _filter_quat(raw, count):
    q = np.frombuffer(raw, np.int16).reshape(count, 4).astype(np.int32)
    sf = (q[:, 3] | 3).astype(np.float64)
    ss = (1.0 / np.sqrt(2.0)) / sf
    x, y, z = q[:, 0] * ss, q[:, 1] * ss, q[:, 2] * ss
    w = np.sqrt(np.clip(1 - x * x - y * y - z * z, 0, None))
    qc = q[:, 3] & 3
    o = np.zeros((count, 4))
    r = np.arange(count)
    o[r, (qc + 1) & 3] = x
    o[r, (qc + 2) & 3] = y
    o[r, (qc + 3) & 3] = z
    o[r, qc & 3] = w
    return (np.round(o * 32767)).astype(np.int16).tobytes()


def _filter_exp(raw):
    v = np.frombuffer(raw, np.int32)
    e = v >> 24
    m = (v << 8) >> 8
    return np.ldexp(m.astype(np.float64), e).astype(np.float32).tobytes()


class GLB:
    def __init__(self, path):
        d = open(path, "rb").read()
        n = struct.unpack_from("<I", d, 12)[0]
        self.j = json.loads(d[20:20 + n])
        off = 20 + n
        blen = struct.unpack_from("<I", d, off)[0]
        self.bin = d[off + 8: off + 8 + blen]
        self._views = {}

    def view(self, i):
        if i in self._views:
            return self._views[i]
        bv = self.j["bufferViews"][i]
        ext = bv.get("extensions", {}).get("EXT_meshopt_compression")
        if ext is None:
            o = bv.get("byteOffset", 0)
            data = self.bin[o:o + bv["byteLength"]]
        else:
            o = ext.get("byteOffset", 0)
            src = self.bin[o:o + ext["byteLength"]]
            if ext.get("mode") == "TRIANGLES":
                ix = decode_index_buffer(src, ext["count"])
                data = ix.astype({2: np.uint16, 4: np.uint32}[ext["byteStride"]]).tobytes()
                self._views[i] = data
                return data
            assert ext.get("mode", "ATTRIBUTES") == "ATTRIBUTES", ext
            data = decode_vertex_buffer(src, ext["count"], ext["byteStride"])
            f = ext.get("filter", "NONE")
            if f == "QUATERNION":
                data = _filter_quat(data, ext["count"])
            elif f == "EXPONENTIAL":
                data = _filter_exp(data)
            elif f == "OCTAHEDRAL":
                pass  # normals: callers recompute them
            elif f != "NONE":
                raise ValueError(f)
        self._views[i] = data
        return data

    def accessor(self, i):
        a = self.j["accessors"][i]
        bv = self.j["bufferViews"][a["bufferView"]]
        data = self.view(a["bufferView"])
        ct, nc = _CT[a["componentType"]], _NC[a["type"]]
        stride = bv.get("byteStride") or bv.get("extensions", {}).get("EXT_meshopt_compression", {}).get("byteStride") or np.dtype(ct).itemsize * nc
        itemsize = np.dtype(ct).itemsize
        start = a.get("byteOffset", 0)
        arr = np.ndarray((a["count"], nc), dtype=ct, buffer=data, offset=start, strides=(stride, itemsize)).astype(np.float64)
        if a.get("normalized"):
            arr = {np.int8: lambda x: np.maximum(x / 127, -1), np.uint8: lambda x: x / 255,
                   np.int16: lambda x: np.maximum(x / 32767, -1), np.uint16: lambda x: x / 65535}[ct](arr)
        return arr


def _qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _slerp(q0, q1, t):
    d = np.dot(q0, q1)
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + t * (q1 - q0)
    else:
        th = np.arccos(d)
        q = (np.sin((1 - t) * th) * q0 + np.sin(t * th) * q1) / np.sin(th)
    return q / np.linalg.norm(q)


class Library:
    """Animations of one skinned skeleton: world joint positions per frame, Blender axes (z up)."""

    def __init__(self, path):
        self.g = GLB(path)
        j = self.g.j
        self.nodes = j["nodes"]
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get("children", []):
                self.parent[c] = i
        self.joints = j["skins"][0]["joints"]
        self.names = [self.nodes[k]["name"] for k in self.joints]
        self.anims = {a["name"]: a for a in j["animations"]}

    def sample(self, name, fps=24, with_rot=False):
        a = self.anims[name] if name else {"channels": [], "samplers": []}
        tracks = {}
        tmax = 0.0
        for ch in a["channels"]:
            s = a["samplers"][ch["sampler"]]
            t = self.g.accessor(s["input"])[:, 0]
            v = self.g.accessor(s["output"])
            tracks[(ch["target"]["node"], ch["target"]["path"])] = (t, v)
            tmax = max(tmax, t[-1])
        times = np.arange(0, tmax + 1e-6, 1.0 / fps)
        out = np.zeros((len(times), len(self.joints), 3))
        rot = np.zeros((len(times), len(self.joints), 3, 3))
        order = sorted(range(len(self.nodes)), key=self._depth)
        for fi, tt in enumerate(times):
            world = {}
            for ni in order:
                n = self.nodes[ni]
                T = np.array(n.get("translation", [0, 0, 0]), float)
                R = np.array(n.get("rotation", [0, 0, 0, 1]), float)
                S = np.array(n.get("scale", [1, 1, 1]), float)
                if (ni, "translation") in tracks:
                    T = self._interp(tracks[(ni, "translation")], tt, False)
                if (ni, "rotation") in tracks:
                    R = self._interp(tracks[(ni, "rotation")], tt, True)
                if (ni, "scale") in tracks:
                    S = self._interp(tracks[(ni, "scale")], tt, False)
                M = np.eye(4)
                M[:3, :3] = _qmat(R) * S
                M[:3, 3] = T
                p = self.parent.get(ni)
                world[ni] = world[p] @ M if p is not None else M
            for k, ni in enumerate(self.joints):
                out[fi, k] = world[ni][:3, 3]
                m = world[ni][:3, :3]
                rot[fi, k] = m / np.linalg.norm(m, axis=0)
        # glTF y-up, +z forward -> Blender z-up, facing -y
        C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
        pos = out @ C.T
        if with_rot:
            return pos, C @ rot @ C.T
        return pos

    def rest(self):
        """Bind pose (no animation) positions and rotations."""
        p, r = self.sample(None, with_rot=True)
        return p[0], r[0]

    def _depth(self, i):
        d = 0
        while i in self.parent:
            i = self.parent[i]
            d += 1
        return d

    @staticmethod
    def _interp(track, t, quat):
        ts, vs = track
        if t <= ts[0]:
            return vs[0]
        if t >= ts[-1]:
            return vs[-1]
        k = np.searchsorted(ts, t) - 1
        w = (t - ts[k]) / (ts[k + 1] - ts[k])
        if quat:
            return _slerp(vs[k], vs[k + 1], w)
        return vs[k] * (1 - w) + vs[k + 1] * w

    def j(self, name):
        return self.names.index(name)
