# Fetch HSRD-100 real human scans (CC-BY-4.0) on the pod (the LFS CDN is blocked in dev containers).
#   python3 fetch.py SCANS.json OUT_DIR [lod1|lod2|lod0]
import json, sys, os, urllib.request, zipfile, shutil
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; LOD = sys.argv[3] if len(sys.argv) > 3 else 'lod1'
B = 'https://huggingface.co/datasets/digitalrealitylab/HSRD-100/resolve/main/data'
suf = {'lod0': 'Scan-LOD0', 'lod1': 'Scan-LOD1', 'lod2': 'Scan-LOD2'}[LOD]
for s in S['scans']:
  i = s['id']; p = i.split('-')[0]; d = os.path.join(OUT, i); os.makedirs(d, exist_ok=True)
  z = os.path.join(d, '%s.zip' % suf)
  import glob as _g
  if _g.glob(d + '/**/*.obj', recursive=True): print('FETCH', i, 'have'); continue
  if not os.path.exists(z):
    url = '%s/%s/%s/scans/%s-%s.zip' % (B, p, i, i, suf)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'TidewrightPipelines/1.0'}), timeout=600) as r, open(z + '.part', 'wb') as f:
      shutil.copyfileobj(r, f, 1 << 20)
    os.rename(z + '.part', z)
  zipfile.ZipFile(z).extractall(d)
  for m in ('person_meta', 'pose_meta'):
    try:
      urllib.request.urlretrieve('%s/%s/%s/metadata/%s.json' % (B, p, i, m), os.path.join(d, m + '.json'))
    except Exception as e: print('meta', i, m, e)
  fs = [os.path.relpath(os.path.join(r, f), d) for r, _, ff in os.walk(d) for f in ff]
  print('FETCH', i, os.path.getsize(z) >> 20, 'MB', [f for f in fs if not f.endswith('.zip')][:12])
