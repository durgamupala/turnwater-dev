# One index over all libraries -> ranked candidates per catalog item. usage: search.py META OUT.json
import json,re,sys,collections,math
from os.path import dirname
sys.path.insert(0,dirname(__file__)); from items import items
M,OUT=sys.argv[1:3]
CAP=re.compile(r'photogram|photo ?scan|3d ?scan|scann(ed|ing)|\bscan\b|metashape|reality ?capture|realityscan|polycam|kiri ?engine|scaniverse|\bartec|einscan|agisoft|meshroom|photo ?scann|lidar|structured light|fotogram|zephyr|trnio|qlone|digitali[sz]ed|numeris|heritage|museum|museo|musee|musée|archaeolog|archeolog',re.I)
STYLE=re.compile(r'low ?-?poly|styli[sz]ed|cartoon|voxel|hand ?-?paint|toon|anime|pixel|chibi|blocky|sci-?fi|cyberpunk|fantasy|steampunk|zbrush|sculpt(ing|ed)?\b|3d ?print|stl\b|minecraft|roblox|gmod|vrchat|maya ?student|exercise|homework|tutorial',re.I)
BRAND=re.compile(r'star ?wars|harry potter|marvel|disney|pok[eé]mon|nintendo|mario|zelda|fortnite|valorant|counter ?-?strike|cs ?go|skyrim|witcher|warcraft|league of legends|genshin|overwatch|halo\b|doom\b|half-?life|fallout|resident evil|minecraft|roblox|gta\b|lego|coca|pepsi|nike|adidas|puma\b|gucci|prada|louis vuitton|apple (watch|mac|ip)|i ?phone|samsung|sony|playstation|xbox|nokia|nescaf|starbucks|mcdonald|bmw|mercedes|audi|toyota|honda|ford\b|ferrari|porsche|lambo|tesla|volkswagen|chevrolet|nissan|mazda|jeep|jaguar|bentley|rolls|bugatti|harley|yamaha|kawasaki|ducati|suzuki|vespa|boeing|airbus|cessna|spacex|nasa|ikea|hello kitty|simpsons|naruto|one piece|dragon ball|anime|batman|joker|spider-?man|hogwarts|futurama|rick and morty|adventure time|titanic|thomas the tank|assassin|mandalorian|hobbit|lord of the rings|sword art|undertale|among us|bendy|sonic\b|kfc|caterpillar|\bcat [0-9]|john deere|kuka|makita|bosch|dewalt|milwaukee|hilti|stihl|ripped|not my model|i do not own',re.I)
LAUNDER=re.compile(r'megascan|quixel|turbo ?squid|cg ?trader|evermotion|unreal|epic games|artstation|tripo\b|tripo_|tripo ?(ai|3d)|\[tripo|meshy|rodin|ai[- ]?generated|generated (by|with) ai|hunyuan|trellis|genie|kaedim|csm\.ai|ripped|extracted from|sketchup warehouse|3d warehouse|free3d|not my (work|model)|credit to the (original|owner)|downloaded from',re.I)
MULTI=re.compile(r'\b(scene|room|pack|kit|set of|collection|diorama|interior|environment|level|asset(s)?|props|bundle|part|parts|broken|wip|test|character|person|people|man|woman|girl|boy|portrait|bust|warrior|soldier|sculpture|statue|relief|figur(e|ine)|toy|logo|icon|game ready pack)\b',re.I)
L=[dict(x,inc=re.compile(x['inc'],re.I),exc=re.compile(x['exc'],re.I) if x['exc'] else None) for x in items()]
big=re.compile('|'.join(x['inc'].pattern for x in L),re.I)
res={x['id']:collections.defaultdict(list) for x in L}; cnt=collections.Counter()
def put(name,rec,extra=''):
    if not big.search(name): return
    for x in L:
        m=x['inc'].search(name)
        if m and not(x['exc'] and x['exc'].search(name)): res[x['id']][rec['src']].append(dict(rec,name=name))
licc=collections.Counter(); seen=set()
for l in open(M+'/tv.jsonl'):
    v=json.loads(l); licc[v['lic']]+=1; seen.add(v['uid'])
    n=v['name'].replace('_',' ') if v['name'] else ''; 
    if not big.search(n): continue
    txt=' '.join([n]+v['tags']+[v['desc']]); cap=bool(CAP.search(txt)); 
    if BRAND.search(txt): cnt['brand/fan']+=1; continue
    if LAUNDER.search(txt+' '+(v['disp'] or '')): cnt['re-uploads / AI-made']+=1; continue
    if STYLE.search(' '.join([n]+v['tags']+[v['desc'][:200]])): cnt['stylised']+=1; continue
    f=v['faces'] or 0
    if f<300 or f>3_000_000: continue
    multi=bool(MULTI.search(n)); words=len(n.split())
    s=(3 if cap else 0)+(1.2 if v['pbr'] else 0)+(.8 if (v['tex'] or 0)>=4096 else .3 if (v['tex'] or 0)>=2048 else 0)-(2 if multi else 0)-.12*words+(.5 if v['lic'].startswith('CC0') else 0)+(.4 if any(re.search(r'museum|heritage|scan',(v['user'] or '')+(v['disp'] or ''),re.I) for _ in [0]) else 0)-(1 if f>1_000_000 else 0)-(.5 if f<2000 else 0)
    put(n,dict(src='sketchfab',uid=v['uid'],lic='CC0' if v['lic'].startswith('CC0') else 'CC-BY',cap=cap,pbr=bool(v['pbr']),tex=v['tex'],faces=f,by=v['disp'] or v['user'],user=v['user'],s=round(s,2),multi=multi,glb=v['glb'],desc=v['desc'][:160]))
for l in open(M+'/gso.jsonl'):
    v=json.loads(l); put(v['name'],dict(src='gso',uid=v['id'],lic='CC-BY',cap=True,faces=v['triangles'],by='Google Research',s=4-(2 if v['brand'] else 0),size=v['size_metres'],brand=v['brand']))
ABT={'sofa':'sofa','table lamp':'table_lamp'}
for l in open(M+'/abo.jsonl'):
    v=json.loads(l); put((v['name'] or '')[:160],dict(src='abo',uid=v['id'],lic='CC-BY',cap=False,faces=v['triangles'],by='Amazon.com',s=2,size=v['size_metres'],brand=v['brand'],pt=v['product_type']))
for k,v in json.load(open(M+'/../ph.json')).items(): put(v['name']+' '+k.replace('_',' '),dict(src='polyhaven',uid=k,lic='CC0',cap='photoscan' in ' '.join(v['tags']+[v.get('description') or '']).lower(),faces=v.get('polycount'),by=', '.join(v['authors']),s=5,size=[d/1000 for d in v.get('dimensions') or []]))
for l in open(M+'/si.jsonl'):
    v=json.loads(l); put(v['title'],dict(src='smithsonian',uid=v['id'],lic='CC0',cap=True,faces=v['triangles'],by='Smithsonian',s=4))
for l in open(M+'/sr_meta.jsonl'):
    v=json.loads(l); put(re.sub(r'(?<=[a-z])(?=[A-Z])',' ',v['asset']).replace('_',' '),dict(src='simready',uid=v['asset'],lic='CC-BY',cap=False,faces=v['triangles'],by='NVIDIA SimReady',s=2))
out={}
print(licc,dict(cnt))
for x in L:
    r=res[x['id']]; o={}
    for s,a in r.items(): a.sort(key=lambda z:-z['s']); 
    sk=r.get('sketchfab',[]); n_cap=sum(z['cap'] and not z['multi'] for z in sk)
    o={'counts':{'sk_captured':n_cap,'sk_all':len(sk),**{s:len(a) for s,a in r.items() if s!='sketchfab'}},'top':{s:a[:40] for s,a in r.items()}}
    out[x['id']]=o; print(x['era'],x['id'],o['counts'])
json.dump(out,open(OUT,'w'))
