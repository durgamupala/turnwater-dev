#!/usr/bin/env python3
"""Lossless WebP for PNG textures inside shipped glbs (build step, dist only).

Every PNG image in the glb is re-encoded as LOSSLESS WebP: decoded pixels are bit-identical, so the look is
unchanged, but the bytes roughly halve (era4_locomotive 13.1 -> ~7 MB). Geometry is not decoded or re-encoded:
the BIN chunk is rebuilt range by range (plain bufferViews and EXT_meshopt_compression ranges copied as they
are, offsets remapped), so meshes stay byte-exact. Textures switch to EXT_texture_webp (already used by these
glbs, three's GLTFLoader reads it; Safari 14+).

  python3 -I game/scripts/webp_lossless.py file.glb [...]   (in place; skips glbs without PNGs)
"""
import io, json, struct, sys
from PIL import Image

ALIGN = 16


def pad(n, a=ALIGN):
    return (a - n % a) % a


def convert(path):
    b = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<III', b[:12])
    jl, jt = struct.unpack('<II', b[12:20]); assert jt == 0x4E4F534A
    j = json.loads(b[20:20 + jl])
    bo = 20 + jl; bl, bt = struct.unpack('<II', b[bo:bo + 8]); assert bt == 0x004E4942
    binc = b[bo + 8:bo + 8 + bl]
    imgs = j.get('images', [])
    png = {i for i, im in enumerate(imgs) if im.get('mimeType') == 'image/png' and 'bufferView' in im}
    if not png:
        return None
    bvs = j['bufferViews']
    # every byte range that lives in buffer 0 (the BIN chunk): plain views + meshopt payloads
    ranges = []   # (offset, length, setter)
    for k, v in enumerate(bvs):
        if v.get('buffer', 0) == 0:
            ranges.append((v.get('byteOffset', 0), v['byteLength'], ('bv', k)))
        m = v.get('extensions', {}).get('EXT_meshopt_compression')
        if m and m.get('buffer', 0) == 0:
            ranges.append((m.get('byteOffset', 0), m['byteLength'], ('mo', k)))
    ranges.sort(key=lambda r: r[0])
    img_view = {imgs[i]['bufferView']: i for i in png}
    out = bytearray(); saved = 0
    for off, ln, (kind, k) in ranges:
        data = binc[off:off + ln]
        if kind == 'bv' and k in img_view:
            im = Image.open(io.BytesIO(data)); im.load()
            o = io.BytesIO(); im.save(o, 'WEBP', lossless=True, quality=80, method=4)
            w = o.getvalue()
            # guard: decoded pixels must match exactly
            if Image.open(io.BytesIO(w)).convert(im.mode).tobytes() != im.tobytes():
                raise SystemExit(f'{path}: lossless check failed on image {img_view[k]}')
            saved += ln - len(w); data = w; imgs[img_view[k]]['mimeType'] = 'image/webp'
        out += b'\0' * pad(len(out)); new = len(out); out += data
        if kind == 'bv':
            bvs[k]['byteOffset'] = new; bvs[k]['byteLength'] = len(data)
        else:
            bvs[k]['extensions']['EXT_meshopt_compression']['byteOffset'] = new
    out += b'\0' * pad(len(out), 4)
    j['buffers'][0]['byteLength'] = len(out)
    for t in j.get('textures', []):
        s = t.get('source')
        if s in png:
            del t['source']; t.setdefault('extensions', {})['EXT_texture_webp'] = {'source': s}
    for key in ('extensionsUsed', 'extensionsRequired'):
        lst = j.setdefault(key, [])
        if 'EXT_texture_webp' not in lst:
            lst.append('EXT_texture_webp')
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * pad(len(js), 4)
    glb = struct.pack('<III', magic, ver, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js \
        + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
    open(path, 'wb').write(glb)
    return len(b), len(glb)


if __name__ == '__main__':
    tb = ta = 0
    for f in sys.argv[1:]:
        r = convert(f)
        if r:
            tb += r[0]; ta += r[1]; print(f'webp {f} {r[0] / 1e6:.1f} -> {r[1] / 1e6:.1f} MB')
    print(f'webp total {tb / 1e6:.1f} -> {ta / 1e6:.1f} MB')
