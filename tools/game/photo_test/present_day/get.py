import json,urllib.request,os,sys
def g(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch-client/1.0'}),timeout=120).read()
MODELS=json.load(open('/tmp/ph3/models.json'))
for n in sys.argv[1:]:
    n,_,res=n.partition(':'); res=res or '1k'; f=json.loads(g(f'https://api.polyhaven.com/files/{n}'))
    if n in MODELS:
        e=f['gltf'].get(res) or f['gltf']['1k']; e=e['gltf']; d=f'/tmp/w16/a/{n}'; os.makedirs(d,exist_ok=True); open(f'{d}/{n}.gltf','wb').write(g(e['url'])); s=0
        for k,v in e['include'].items(): p=os.path.normpath(f'{d}/{k}'); assert p.startswith(d); os.makedirs(os.path.dirname(p),exist_ok=True); b=g(v['url']); s+=len(b); open(p,'wb').write(b)
        print(n,s>>10,'KB')
    elif 'hdri' in f: b=g(f['hdri'][res]['hdr']['url']); open(f'/tmp/w16/a/{n}.hdr','wb').write(b); print(n,len(b)>>10)
    else:
        d=f'/tmp/w16/a/{n}'; os.makedirs(d,exist_ok=True)
        for m in ('Diffuse','nor_gl','Rough','Displacement','AO'):
            if m in f: open(f'{d}/{m}.jpg','wb').write(g(f[m]['2k']['jpg']['url']))
        print(n,'tex')
