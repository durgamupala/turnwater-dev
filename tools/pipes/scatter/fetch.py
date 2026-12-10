# Ground cover pipeline, step 1: real scanned plants, grass, stones and debris (Poly Haven, CC0) -> game-ready glbs.
# Each asset: 1k glTF download, joined, decimated to its triangle budget as LOD0 plus a 30% LOD1, base at y=0,
# alpha cut-outs kept (grass blades, leaves), exported glb; then webp + meshopt with gltf-transform.
#   python3 fetch.py ASSETS.json OUT_DIR BLENDER_PY GT
import json, os, sys, subprocess, urllib.request
L = json.load(open(sys.argv[1])); OUT = sys.argv[2]; BPY = sys.argv[3]; GT = sys.argv[4]
os.makedirs(OUT, exist_ok=True); C = '/tmp/scatter_src'
def get(u, p):
  if not os.path.exists(p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
ONLY = sys.argv[5].split(',') if len(sys.argv) > 5 else None
for a in L['assets']:
  if ONLY and a['id'] not in ONLY: continue
  if a.get('skip') and not ONLY: print('SKIP', a['id'], a['skip']); continue
  i = a['id']; f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + i, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  g = f['gltf']['1k']['gltf']; d = os.path.join(C, i); src = os.path.join(d, os.path.basename(g['url']))
  get(g['url'], src)
  for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
  raw = os.path.join(OUT, i + '_raw.glb')
  HERE = os.path.dirname(os.path.abspath(__file__))
  if a.get('kind') == 'tree' and not a.get('no_cards'):   # trees: billboard cloud (cards.py), not card thinning
    r = subprocess.run([BPY, os.path.join(HERE, 'cards.py'), '--', src, raw, str(a['tris']), i, str(a.get('cards', 150)), str(a.get('cards_far', 40))], capture_output=True, text=True)
  else:
    r = subprocess.run([BPY, os.path.join(HERE, 'prep.py'), '--', src, raw, str(a['tris']), i, '1' if a.get('split', True) else '0'], capture_output=True, text=True)
  line = [l for l in r.stdout.splitlines() if l.startswith('PREP')]
  if not line: print('FAIL', i, r.stdout[-800:], r.stderr[-800:]); continue
  bf = [l for l in r.stdout.splitlines() if l.startswith('BUDGET_FAIL')]
  if bf: print('FAIL', i, 'over triangle budget', bf[:4], flush=True); continue
  # white patches + material sanity (qa/delight.py, patch mode: scans keep their photo albedo, only clumped pale
  # blotches are recoloured; roughness floored so grass/rock don't read wet)
  env = dict(os.environ, DELIGHT_MODE='patch', ROUGH_MIN=str(a.get('rough_min', 0.45)))
  r = subprocess.run([BPY, os.path.join(HERE, '..', 'qa', 'delight.py'), '--', raw, raw + '.d.glb', os.path.join(OUT, i + '_delight.json')], capture_output=True, text=True, env=env)
  dl = [l for l in r.stdout.splitlines() if l.startswith('DELIGHT')]
  if not dl or not os.path.exists(raw + '.d.glb'): print('FAIL', i, 'delight', r.stdout[-400:], r.stderr[-400:]); continue
  if not dl[0].startswith('DELIGHT PASS'): print('FAIL', i, 'white patches remain', dl[0][:300], flush=True); continue
  os.replace(raw + '.d.glb', raw)
  out = os.path.join(OUT, i + '.glb')
  subprocess.run(GT.split() + ['resize', raw, out + '.t.glb', '--width', '1024', '--height', '1024'], capture_output=True)
  subprocess.run(GT.split() + ['webp', out + '.t.glb', out + '.u.glb', '--quality', '82'], capture_output=True)
  subprocess.run(GT.split() + ['meshopt', out + '.u.glb', out, '--level', 'high'], capture_output=True)
  os.makedirs(os.path.join(OUT, '..', '..', '..', 'assets', 'scatter_bl'), exist_ok=True); os.replace(out + '.u.glb', os.path.join(OUT, '..', '..', '..', 'assets', 'scatter_bl', i + '_bl.glb')); os.remove(out + '.t.glb'); os.remove(raw)
  print('OK', i, line[0], os.path.getsize(out) // 1024, 'KB', flush=True)
