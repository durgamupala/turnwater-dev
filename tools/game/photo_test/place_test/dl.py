import json,subprocess,os
from concurrent.futures import ThreadPoolExecutor as P
def g(u,o=None): return subprocess.run(['curl','-s','-f','--retry','3','-A','asset-fetch-client/1.0',u]+(['-o',o] if o else []),capture_output=True).stdout
J=[]
for w in ['coast_rocks_03','coast_rocks_01']:
    r=json.loads(g('https://api.polyhaven.com/files/'+w))['gltf']['2k']['gltf']; b=f'/tmp/ph3/{w}/'; J.append((r['url'],b+w+'.gltf'))
    for n,x in r['include'].items():
        assert '..' not in n; J.append((x['url'],b+n))
for w in []:
    f=json.loads(g('https://api.polyhaven.com/files/'+w)); print(w,list(f)[:12])
    for m in ('Diffuse','Displacement','nor_gl','AO'):
        if m in f: J.append((f[m]['2k']['jpg']['url'],f'/tmp/ph3/{w}/{m}.jpg'))
for _,o in J: os.makedirs(os.path.dirname(o),exist_ok=True)
with P(8) as p: list(p.map(lambda a:g(*a),J))
