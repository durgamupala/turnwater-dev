# contact sheets: one row per catalog item. thumbs.py cand.json idx.tsv OUTDIR
import sys,json,os,subprocess,io,time
from os.path import dirname
sys.path.insert(0,dirname(__file__)); import tvthumb
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
C=json.load(open(sys.argv[1])); O=sys.argv[3]; os.makedirs(O+'/t',exist_ok=True); H='https://huggingface.co/datasets/codepawl/'
rows={}
for k,v in C.items():
    t=v['top']; sk=t.get('sketchfab',[]); cap=[]; us={}
    for z in sk:
        if z['cap'] and us.get(z['user'],0)<2: cap.append(z); us[z['user']]=us.get(z['user'],0)+1
    cap=cap[:6]; oth=[z for z in sk if not z['cap']][:3]
    cl=[z for s in('polyhaven','smithsonian','simready','gso','abo') for z in t.get(s,[])[:2]][:3]
    rows[k]=cap+oth+cl
need={z['uid'] for r in rows.values() for z in r if z['src']=='sketchfab'}; idx={}
for l in open(sys.argv[2]):
    n,lo,cs,m=l.rstrip('\n').split('\t'); u=n.rsplit('/',1)[-1].split('.')[0]
    if u in need: idx[u]=(int(lo),int(cs),int(m))
def url(z):
    return {'polyhaven':f'https://cdn.polyhaven.com/asset_img/thumbs/{z["uid"]}.png?width=256&height=256','smithsonian':H+f'smithsonian-3d-glb/resolve/main/thumbs/{z["uid"]}.webp','simready':H+f'simready-glb/resolve/main/thumbs/{z["uid"]}.webp','gso':H+f'scanned-objects-glb/resolve/main/thumbs/{z["uid"]}.webp','abo':H+f'abo-glb/resolve/main/thumbs/{z["uid"]}.webp'}[z['src']]
def fetch(z):
    p=f'{O}/t/{z["src"]}_{z["uid"]}.jpg'
    if os.path.exists(p): return
    try:
        if z['src']=='sketchfab':
            if z['uid'] not in idx: return
            b=tvthumb.get(*idx[z['uid']])
        else:
            for k in range(5):
                b=subprocess.run(['curl','-sfL','-m','40',url(z)],capture_output=True).stdout
                if b: break
                time.sleep(8)
        im=Image.open(io.BytesIO(b)).convert('RGBA'); bg=Image.new('RGBA',im.size,(90,90,90,255)); bg.alpha_composite(im); im=bg.convert('RGB'); im.thumbnail((256,256)); im.save(p,quality=85)
    except Exception as e: print('x',z['uid'],e,flush=True)
A=[z for r in rows.values() for z in r]; print(len(A),flush=True); t=time.time()
with ThreadPoolExecutor(6) as ex: list(ex.map(fetch,A))
print('fetched',time.time()-t)
json.dump(rows,open(O+'/rows.json','w'))
