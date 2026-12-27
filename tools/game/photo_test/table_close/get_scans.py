import json,urllib.request,os,sys
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch-client/1.0'}),timeout=120).read()
for a in sys.argv[2:]:
    f=json.loads(get(f'https://api.polyhaven.com/files/{a}'))['gltf']; r=sys.argv[1] if sys.argv[1] in f else '1k'; g=f[r]['gltf']; d=f'/tmp/w11/ph/{a}'; os.makedirs(d,exist_ok=True); open(f'{d}/{a}.gltf','wb').write(get(g['url']))
    for n,i in g['include'].items():
        p=os.path.normpath(f'{d}/{n}'); assert p.startswith(d); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(get(i['url']))
    print(a,r,sum(v['size'] for v in g['include'].values())//1000,'KB')
    open(d+'/thumb.png','wb').write(get(f'https://cdn.polyhaven.com/asset_img/thumbs/{a}.png?width=300&height=300')) if 0 else None
