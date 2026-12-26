import json,urllib.request,os,concurrent.futures as cf
def G(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch-client/1.0'}),timeout=90).read()
def model(n):
    f=json.loads(G('https://api.polyhaven.com/files/'+n))['gltf']['2k']['gltf']; d='/tmp/w9/ph/'+n; os.makedirs(d,exist_ok=True); open(d+'/m.gltf','wb').write(G(f['url']))
    for k,v in f['include'].items():
        if '..' in k or k.startswith('/'): continue
        os.makedirs(os.path.dirname(d+'/'+k) or d,exist_ok=True); open(d+'/'+k,'wb').write(G(v['url']))
    return n
def tex(n):
    f=json.loads(G('https://api.polyhaven.com/files/'+n)); r=[]
    for k,o in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        if k in f: open(f'/tmp/w9/ph/{n}_{o}.jpg','wb').write(G(f[k]['2k']['jpg']['url'])); r.append(o)
    return n,r
T=json.loads(G('https://api.polyhaven.com/assets?type=textures')); F=[k for k,v in T.items() if 'fabric' in v['categories']]; print(F)
with cf.ThreadPoolExecutor(4) as x:
    A=[x.submit(model,n) for n in ('WoodenChair_01','painted_wooden_chair_01','painted_wooden_chair_02')]+[x.submit(tex,n) for n in F if 'gingham' in n][:1]
    for a in A:
        try: print(a.result())
        except Exception as e: print(repr(e)[:150])
