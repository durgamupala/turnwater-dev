import os,sys,json,urllib.request,base64,io,concurrent.futures as cf,time
from PIL import Image
K=os.environ['RUNPOD_API_KEY']
def call(url,data=None):
    r=urllib.request.Request(url,data=json.dumps(data).encode() if data else None,headers={'Authorization':'Bearer '+K,'Content-Type':'application/json','User-Agent':'asset-fetch-client/1.0'}); return json.load(urllib.request.urlopen(r,timeout=170))
def one(j):
    n,ep,src,p,seed=j; r=None
    try:
        im=Image.open(src).convert('RGB'); im.thumbnail((864,1536)); b=io.BytesIO(); im.save(b,'JPEG',quality=93); u='data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
        i={'prompt':p,'images':[u],'seed':seed}; i.update({'aspect_ratio':'match_input_image'} if ep=='p-image-edit' else {'size':'1024*1280','output_format':'png'})
        r=call(f'https://api.runpod.ai/v2/{ep}/runsync',{'input':i})
        for _ in range(50):
            if r.get('status') not in('IN_QUEUE','IN_PROGRESS'): break
            time.sleep(3); r=call(f'https://api.runpod.ai/v2/{ep}/status/'+r['id'])
        o=r['output']; u=o.get('image_url') or o.get('result') or (o.get('images') or [None])[0]
        B_=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch-client/1.0'}),timeout=60).read(); open(f'ed/{n}.png','wb').write(B_); q=Image.open(f'ed/{n}.png'); return f"{n} {q.size} cost {o.get('cost')}"
    except Exception as e: return n+' '+repr(e)[:200]+' '+str(getattr(e,'read',lambda:b'')())[:200]+str(r)[:300]
with cf.ThreadPoolExecutor(4) as x:
    for l in x.map(one,json.load(open(sys.argv[1]))): print(l,flush=True)
