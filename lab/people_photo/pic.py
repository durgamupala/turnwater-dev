# pic.py JOBS.json : ordered pictures from p-image-2; prints and logs the cost of each. job = {n, prompt, images:[paths], ar, seed}
import os,sys,json,urllib.request,base64,io,concurrent.futures as cf,time
from PIL import Image
K=os.environ['RUNPOD_API_KEY']; UA='asset-fetch-client/1.0'
def call(url,data=None):
    r=urllib.request.Request(url,data=json.dumps(data).encode() if data else None,headers={'Authorization':'Bearer '+K,'Content-Type':'application/json','User-Agent':UA}); return json.load(urllib.request.urlopen(r,timeout=170))
def uri(p):
    im=Image.open(p).convert('RGB'); im.thumbnail((1536,1536)); b=io.BytesIO(); im.save(b,'JPEG',quality=94); return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
def one(j):
    r=None
    try:
        i={'prompt':j['prompt'],'seed':j.get('seed',1),'mode':'quality','aspect_ratio':j.get('ar','2:3')}
        if j.get('images'): i['images']=[uri(p) for p in j['images']]
        r=call('https://api.runpod.ai/v2/p-image-2/runsync',{'input':i})
        for _ in range(60):
            if r.get('status') not in('IN_QUEUE','IN_PROGRESS'): break
            time.sleep(3); r=call('https://api.runpod.ai/v2/p-image-2/status/'+r['id'])
        o=r['output']; u=o.get('image_url') or o.get('result') or (o.get('images') or [None])[0]
        open(f"pics/{j['n']}.png",'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60).read())
        open('cost.log','a').write(json.dumps({**j,'cost':o.get('cost')})+'\n')
        return f"{j['n']} {Image.open('pics/'+j['n']+'.png').size} {o.get('cost')}"
    except Exception as e: return j['n']+' '+repr(e)[:200]+' '+str(getattr(e,'read',lambda:b'')())[:200]+str(r)[:300]
with cf.ThreadPoolExecutor(4) as x:
    for l in x.map(one,json.load(open(sys.argv[1]))): print(l,flush=True)
