"""Makes a built page smaller: the files the host only takes as text are packed (gzip) before they are written as text. Nothing is lost.
python3 lab/preview/squeeze.py <built folder>      The page's shim.js unpacks them (battle/shim.js and day_shim.js know both kinds)."""
import base64, glob, gzip, json, os, sys
was = now = 0
for f in glob.glob(sys.argv[1] + '/**/*.json', recursive=True):
    s = open(f).read()
    if not s.startswith('[{"b64"'): continue
    z = base64.b64encode(gzip.compress(base64.b64decode(json.loads(s)[0]['b64']), 9, mtime=0)).decode(); was += len(s); now += min(len(s), len(z))
    if len(z) < len(s) * .97: json.dump([{'gz': z}], open(f, 'w'))
print(f'packed {was / 1e6:.1f} MB to {now / 1e6:.1f} MB')
