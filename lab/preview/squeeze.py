"""Makes a built page smaller. python3 lab/preview/squeeze.py <built folder>, as the last build step; running it twice changes nothing.
1. The wall's soldiers (every point of every man in every picture): stored as the change from the picture before, positions to half a millimetre.
2. The airship's textures lose their sharpest size, which no phone can show at that distance.
3. Files the host only takes as text are packed (gzip) before they are written as text.
The page's shim.js undoes 1 and 3 (battle/shim.js knows all, day_shim.js only 3)."""
import base64, glob, gzip, json, os, struct, sys

SHIP = [f'ship_{k}.ktx2.json' for k in ('hull_normal', 'hull_orm', 'hull_base', 'car_normal', 'car_base', 'car_orm', 'car_emissive')]

def half(b):
    """a KTX2 file without its largest level, untouched otherwise"""
    h = list(struct.unpack('<9I4I2Q', b[12:80])); vk, ts, w, hh, d, lay, face, n, scheme, dfdO, dfdL, kvO, kvL, sgO, sgL = h
    lv = [struct.unpack('<3Q', b[80 + 24 * i:104 + 24 * i]) for i in range(n)]; assert n > 1 and lay == 0 and face == 1 and scheme in (1, 2)
    sg = b[sgO:sgO + sgL]
    if scheme == 1: sg = sg[:20] + sg[40:]  # the largest level's own entry, 20 bytes, comes first after the 20 of the head
    out = bytearray(80 + 24 * (n - 1)); nd = len(out); out += b[dfdO:dfdO + dfdL]; nk = len(out); out += b[kvO:kvO + kvL]
    while len(out) % 8: out += b'\0'
    ns = len(out) if sg else 0; out += sg; idx = []
    for o, l, u in reversed(lv[1:]): idx.insert(0, (len(out), l, u)); out += b[o:o + l]
    out[:12] = b[:12]; out[12:80] = struct.pack('<9I4I2Q', vk, ts, w // 2, hh // 2, d, lay, face, n - 1, scheme, nd, dfdL, nk if kvL else 0, kvL, ns, len(sg))
    for i, e in enumerate(idx): out[80 + 24 * i:104 + 24 * i] = struct.pack('<3Q', *e)
    return bytes(out)

def men(b, m, F):
    """head as it is, then positions (13 bits) point by point and normals picture by picture, both as the change from the picture before"""
    import numpy as np
    v = m['v']; o = m['i'] * 2 + (2 if m['i'] % 2 else 0) + v * 8; assert len(b) == o + v * F * 9, (len(b), o + v * F * 9)
    P = np.frombuffer(b, '<u2', v * F * 3, o).reshape(F, -1).astype(np.int64); N = np.frombuffer(b, 'i1', v * F * 3, o + v * F * 6).reshape(F, -1).astype(np.int64)
    p = np.minimum((P + 4) >> 3, 8191); d = np.diff(p, axis=0, prepend=p[:1] * 0).T; z = ((d << 1) ^ (d >> 63)).ravel(); n = N >> 1; e = np.diff(n, axis=0, prepend=n[:1] * 0).ravel()
    return b[:o] + (z & 255).astype('u1').tobytes() + (z >> 8).astype('u1').tobytes() + (e & 255).astype('u1').tobytes(), {'o': o, 'c': v * 3, 'F': F}

def main(root):
    was = now = 0
    for f in sorted(glob.glob(root + '/**/*.json', recursive=True)):
        s = open(f).read()
        if not s.startswith('[{"b64"'): continue
        b = base64.b64decode(json.loads(s)[0]['b64']); n = os.path.basename(f); more = {}
        if n in SHIP: b = half(b)
        info = os.path.join(os.path.dirname(f), 'foe.json')
        if n.startswith('foe_') and n.endswith('.bin.json') and os.path.exists(info):
            I = json.load(open(info)); b, vat = men(b, I['sets'][n[4:-9]], I['frames']); more = {'men': vat}
        z = base64.b64encode(gzip.compress(b, 9, mtime=0)).decode(); t = base64.b64encode(b).decode()
        t = json.dumps([{'gz': z, **more}]) if more or len(z) < len(t) * .97 else json.dumps([{**({'half': 1} if n in SHIP else {}), 'b64': t}])
        was += len(s); now += len(t)
        if t != s and (more or n in SHIP or '"gz"' in t[:8]): open(f, 'w').write(t)
    print(f'packed {was / 1e6:.1f} MB to {now / 1e6:.1f} MB')

if __name__ == '__main__': main(sys.argv[1])
