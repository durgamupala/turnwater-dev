import os,json,urllib.request
K=os.environ['RUNPOD_API_KEY']
def call(u,d): return json.load(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(d).encode(),headers={'Authorization':'Bearer '+K,'Content-Type':'application/json','User-Agent':'asset-fetch-client/1.0'}),timeout=170))
for n,p in (('crumb','Macro photograph from straight above of the cut face of a country sourdough bread slice filling the whole picture edge to edge, only crumb, no crust visible, irregular holes, cream coloured, flat even shadowless light, very sharp'),):
    r=call('https://api.runpod.ai/v2/z-image-turbo/runsync',{'input':{'prompt':p,'size':'1024*1024','seed':7,'output_format':'png','enable_safety_checker':False}}); o=r.get('output') or {}; u=o.get('image_url') or o.get('result') or (o.get('images') or [None])[0]; print(n,r.get('status'),o.get('cost'))
    open(n+'.png','wb').write(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch-client/1.0'}),timeout=60).read())
