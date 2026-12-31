"""python3 smaller.py in.ktx2 : gives back the file without its largest size (KTX2, BasisLZ or zstd)."""
import struct, sys
def smaller(b):
    b = bytearray(b); vk, ts, w, h, d, lay, face, lev, sc = struct.unpack_from('<9I', b, 12); do, dl, ko, kl = struct.unpack_from('<4I', b, 48); so, sl = struct.unpack_from('<2Q', b, 64)
    L = [struct.unpack_from('<3Q', b, 80 + 24 * i) for i in range(lev)]; imgs = max(1, lay) * max(1, face) * max(1, d)
    sgd = bytes(b[so:so + sl]) if sl else b''
    if sc == 1: sgd = sgd[:20] + sgd[20 + 20 * imgs:]
    head = bytearray(b[:48]); struct.pack_into('<2I', head, 20, max(1, w >> 1), max(1, h >> 1)); struct.pack_into('<I', head, 40, lev - 1)
    pos = 80 + 24 * (lev - 1); out = bytearray(); dfd = b[do:do + dl]; kvd = b[ko:ko + kl]; ndo = pos; out += dfd; nko = ndo + len(dfd); out += kvd; p = pos + len(out)
    if sgd: pad = -p % 8; out += bytes(pad); p += pad; nso = p; out += sgd; p += len(sgd)
    else: nso = 0
    N = [None] * (lev - 1)
    for i in range(lev - 1, 0, -1):
        o, l, u = L[i]; 
        if sc == 0: pad = -p % 16; out += bytes(pad); p += pad
        N[i - 1] = (p, l, u); out += b[o:o + l]; p += l
    idx = struct.pack('<4I2Q', ndo, len(dfd), nko if kl else 0, kl, nso, len(sgd)); return bytes(head) + idx + b''.join(struct.pack('<3Q', *n) for n in N) + bytes(out)
if __name__ == '__main__': sys.stdout.buffer.write(smaller(open(sys.argv[1], 'rb').read()))
