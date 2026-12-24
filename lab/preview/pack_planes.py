#!/usr/bin/env python3
"""Finishes the planes of day 5 the camp of day 6 and the land-ship of day 7 in an already built page: python3 lab/preview/pack_planes.py <built folder>
The people it shares with the street it reads from there, so a phone loads them once. The aeroplane travels as
text, because an artifact serves no .glb and no .bin; a small fetch in the page turns both back."""
import base64, glob, gzip, json, os, re, shutil, sys
o = sys.argv[1]; pub = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/public'); g = o + '/war/plane.glb'
carry = lambda a, b: json.dump([{'gz': base64.b64encode(gzip.compress(open(a, 'rb').read(), 9, mtime=0)).decode()}], open(b, 'w'))
carry(g, g + '.json'); os.remove(g)
m = o + '/war/marshal.bin'; carry(m, m + '.json'); os.remove(m)  # the Marshal of day 7
for j in glob.glob(o + '/assets/*.js'):
    t = open(j).read()
    def there(m):
        f = m.group(0)
        if any(os.path.exists(f'{o}/{f}{e}') for e in ('', '.json')): return f
        if any(os.path.exists(f'{o}/street/{f}{e}') for e in ('', '.json')): return 'street/' + f
        if f.endswith('.bin'): carry(f'{pub}/{f}', f'{o}/{f}.json')  # the street does not use this one
        else: shutil.copy(f'{pub}/{f}', f'{o}/{f}')
        return f
    n = re.sub(r'(?<![\w/.])next/(?:army|sol_\w|sol05|[mw]_\w+)\.(?:bin|webp)', there, t)
    if n != t: open(j, 'w').write(n)
SHIM = '<script>window.createImageBitmap=undefined;(()=>{const real=window.fetch.bind(window);window.fetch=async(u,q)=>{const url=String(u?.url??u);if(!/\\.(bin|glb)$/.test(url))return real(u,q);const r=await real(url+".json");if(!r.ok)return r;const [{b64,gz}]=await r.json(),b=Uint8Array.from(atob(b64??gz),(c)=>c.charCodeAt(0));return new Response(gz?new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip")):b)}})()</script>'
for p in ('/planes.html', '/camp.html', '/ship.html', '/war.html'): h = open(o + p).read(); assert '<title>' in h and SHIM not in h; i = h.index('<title>'); open(o + p, 'w').write(h[:i] + SHIM + h[i:])
