import json,subprocess
from concurrent.futures import ThreadPoolExecutor as P
def g(u,o=None): return subprocess.run(['curl','-s','-f','--retry','3','-A','asset-fetch-client/1.0',u]+(['-o',o] if o else []),capture_output=True).stdout
f=json.loads(g('https://api.polyhaven.com/files/coast_rocks_03')); print(list(f)); r=f['gltf']; print(list(r))
J=[]
for k,x in r['4k']['gltf']['include'].items():
    if 'textures/' in k and ('diff' in k or 'nor' in k): J.append((x['url'],'/tmp/ph3/coast_rocks_03/'+k)); print(k,x['size']//10**6)
with P(3) as p: list(p.map(lambda a:g(*a),J))
