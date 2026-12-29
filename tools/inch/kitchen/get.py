# fetch Poly Haven things: get.py models|textures res name...
import sys,json,os,urllib.request as u,concurrent.futures as cf
kind,res,names=sys.argv[1],sys.argv[2],sys.argv[3:]
def J(n): 
    r=u.Request(f'https://api.polyhaven.com/files/{n}',headers={'User-Agent':'asset-fetch/1.0'});return json.load(u.urlopen(r))
def dl(url,p):
    if os.path.exists(p):return
    os.makedirs(os.path.dirname(p),exist_ok=True)
    r=u.Request(url,headers={'User-Agent':'asset-fetch/1.0'});open(p,'wb').write(u.urlopen(r).read())
def one(n):
    f=J(n);jobs=[]
    if kind=='models':
        r=res if res in f['gltf'] else sorted(f['gltf'])[0]
        g=f['gltf'][r]['gltf'];b=f'ph/{n}';jobs.append((g['url'],f'{b}/{n}.gltf'))
        for k,v in g['include'].items(): jobs.append((v['url'],f'{b}/{k}'))
    elif kind=='hdris':
        jobs.append((f['hdri'][res]['hdr']['url'],f'ph/hdri/{n}.hdr'))
    else:
        for m,o in (('Diffuse','col'),('nor_gl','nor'),('arm','arm'),('Rough','rough'),('Displacement','disp')):
            if m in f and res in f[m] and 'jpg' in f[m][res]: jobs.append((f[m][res]['jpg']['url'],f'ph/tex/{n}_{o}.jpg'))
    for j in jobs: dl(*j)
    return n
with cf.ThreadPoolExecutor(8) as ex:
    fs={ex.submit(one,n):n for n in names}
    for f in cf.as_completed(fs):
        try:f.result()
        except Exception as e:print('FAIL',fs[f],repr(e))
