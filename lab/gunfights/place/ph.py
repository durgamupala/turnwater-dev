import json,sys,os,urllib.request as u
from concurrent.futures import ThreadPoolExecutor as T
def get(url,p):
    if os.path.exists(p) and os.path.getsize(p): return
    os.makedirs(os.path.dirname(p),exist_ok=True)
    r=u.Request(url,headers={'User-Agent':'asset-fetch/1.0'});d=u.urlopen(r,timeout=100).read();open(p,'wb').write(d)
def files(i): return json.load(u.urlopen(u.Request('https://api.polyhaven.com/files/'+i,headers={'User-Agent':'asset-fetch/1.0'}),timeout=60))
def tex(i,res='2k',maps=('Diffuse','nor_gl','Rough','Displacement')):
    f=files(i)
    for m in maps:
        if m in f:
            r=res if res in f[m] else '1k';e='jpg' if 'jpg' in f[m][r] else 'png';get(f[m][r][e]['url'],f'tx/{i}_{m}_{res}.{e}')
def model(i,res='1k'):
    f=files(i)['blend'][res]['blend'];b=f'mo/{i}/{i}.blend';get(f['url'],b)
    for k,v in f.get('include',{}).items(): get(v['url'],f'mo/{i}/{k}')
def hdr(i,res='2k'): f=files(i)['hdri'][res]['hdr'];get(f['url'],f'hd/{i}.hdr')
k=sys.argv[1];fn={'tex':tex,'model':model,'hdr':hdr,'thumb':lambda i:tex(i,'1k',('Diffuse',))}[k]
def go(i):
    try: fn(i)
    except Exception as e: print(i,e)
with T(8) as p: list(p.map(go,sys.argv[2:]))
