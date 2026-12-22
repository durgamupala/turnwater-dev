import json,sys,urllib.request,os
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'curl/8'}),timeout=60).read()
A=json.loads(get('https://api.polyhaven.com/assets?t=textures'))
if len(sys.argv)<2:
    import re
    for k,v in A.items():
        d=v.get('dimensions') or [0]
        if d[0] and d[0]<=1100: print(k,int(d[0]),end='; ')
    sys.exit()
for a in sys.argv[1:]:
    f=json.loads(get('https://api.polyhaven.com/files/'+a)); print(a,A[a]['dimensions'][0],A[a]['authors'],[k for k in f])
    for m,s in (('Diffuse','d'),('Rough','r'),('nor_gl','n')):
        if m in f: open(f'{a}_{s}.jpg','wb').write(get(f[m]['1k']['jpg']['url']))
