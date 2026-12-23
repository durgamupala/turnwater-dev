# find.py id regex [-exclude regex]: wide search in name+tags for one item, contact sheet of top 36
import sys,json,re,os,io
from os.path import dirname
sys.path.insert(0,dirname(__file__)); import tvthumb; import importlib.util
src=open(dirname(__file__)+'/search.py').read(); ns={'re':re}
exec('\n'.join(l for l in src.split('\n') if re.match(r'(CAP|STYLE|MULTI|LAUNDER)=',l)),ns)
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
M='/tmp/lab/out/b_scans/tmp/meta'; O='/tmp/lab/out/b_scans/tmp/sheets'
def run(jobs):
    J=[(k,re.compile(i,re.I),re.compile(e,re.I) if e else None,[]) for k,i,e in jobs]; big=re.compile('|'.join(i for _,i,_ in jobs),re.I)
    for l in open(M+'/tv.jsonl'):
        if not big.search(l): continue
        v=json.loads(l); n=(v['name'] or ''); nt=n+' '+' '.join(v['tags'])
        if ns['STYLE'].search(nt): continue
        if ns['LAUNDER'].search(nt+' '+v['desc']): continue
        cap=bool(ns['CAP'].search(nt+' '+v['desc']))
        for k,i,e,a in J:
            if i.search(nt) and not (e and e.search(nt)) and 300<(v['faces'] or 0)<3e6:
                a.append(((3 if cap else 0)+(3 if i.search(n) else 0)+(1 if v['pbr'] else 0)+(.5 if v['tex']>=2048 else 0)-(1.5 if ns['MULTI'].search(n) else 0)-.05*len(n.split()),cap,v))
    need={}
    for k,_,_,a in J: a.sort(key=lambda t:-t[0]); print(k,len(a),sum(x[1] for x in a)); [need.setdefault(x[2]['uid']) for x in a[:36]]
    for l in open(M+'/tvidx.tsv'):
        n,lo,cs,m=l.rstrip('\n').split('\t'); u=n.rsplit('/',1)[-1].split('.')[0]
        if u in need: need[u]=(int(lo),int(cs),int(m))
    def f(u):
        p=f'{O}/t/sketchfab_{u}.jpg'
        if os.path.exists(p) or not need[u]: return
        try: im=Image.open(io.BytesIO(tvthumb.get(*need[u]))).convert('RGB'); im.thumbnail((256,256)); im.save(p)
        except Exception as e: print(u,e)
    with ThreadPoolExecutor(6) as ex: list(ex.map(f,need))
    for k,_,_,a in J:
        W=Image.new('RGB',(9*170,4*130),(30,30,30)); d=ImageDraw.Draw(W)
        for i,(s,cap,v) in enumerate(a[:36]):
            p=f'{O}/t/sketchfab_{v["uid"]}.jpg'; x,y=i%9*170,i//9*130
            if os.path.exists(p): im=Image.open(p); im.thumbnail((166,112)); W.paste(im,(x,y+14))
            d.text((x+2,y+1),f'{i}{"C" if cap else "m"} {v["faces"]//1000}k {v["name"][:17]}',fill=(255,230,90))
        W.save(f'{O}/find_{k}.jpg'); json.dump([dict(x[2],cap=x[1],i=i) for i,x in enumerate(a[:36])],open(f'{O}/find_{k}.json','w'))
if __name__=='__main__': run([tuple((a+'||').split('||')[:3]) for a in sys.argv[1:]])
