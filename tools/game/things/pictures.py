"""Realistic source pictures for things, one each: python pictures.py <out folder> [name ...]   (RUNPOD_API_KEY; $0.005 a picture, z-image-turbo)
Every prompt and seed is kept in pictures.json; LIST=counter_pictures.json for the counter's wood."""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.environ.get('LIST') or here + '/pictures.json')); out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def call(path, body=None): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.runpod.ai/v2/z-image-turbo/' + path, json.dumps(body).encode() if body else None, {'Content-Type': 'application/json', 'User-Agent': 'asset-fetch-client/1.0', 'Authorization': 'Bearer ' + os.environ['RUNPOD_API_KEY']}), timeout=60).read())
def one(n):
    t = J['things'][n]; r = call('run', {'input': {'prompt': t['prompt'] + ' ' + J['common'], 'size': J['size'], 'seed': t['seed'], 'output_format': 'png', 'enable_safety_checker': True}})
    for _ in range(60):
        time.sleep(2); s = call('status/' + r['id'])
        if s['status'] in ('COMPLETED', 'FAILED'): break
    o = s.get('output') or {}; u = o.get('image_url') or o.get('result') or (o.get('images') or [None])[0] if isinstance(o, dict) else None
    if not u: return n, s
    open(f'{out}/{n}.png', 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-fetch-client/1.0'}), timeout=60).read()); return n, o.get('cost')
with ThreadPoolExecutor(3) as x:
    for r in x.map(one, sys.argv[2:] or list(J['things'])): print(*r, flush=True)
