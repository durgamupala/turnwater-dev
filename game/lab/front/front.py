# The opening page laid over a packed game: python3 lab/front/front.py PACKED_FOLDER FRONT_FILES_FOLDER   (front files: title.mp4 title.webp trailer.mp4 trailer.webp theme.mp3 card.jpg m/N.webp)
import sys, json, shutil, re, os
H=os.path.dirname(os.path.abspath(__file__)); out,media=sys.argv[1:3]; r=lambda f: open(f'{H}/{f}',encoding='utf8').read()
M=json.loads(r('missions.json')); names=re.search(r'NAMES: Record<number, string> = \{(.*?)\};',open(f'{H}/../../src/first/missions.ts',encoding='utf8').read())[1]
have={int(a):b for a,b in re.findall(r"(\d+): '([^']*)'",names)}|{1:'The first fight'}; mine={m[0]:m[1].replace("'",'’') for p in M for m in p[2]}
assert have==mine, {k:(have.get(k),mine.get(k)) for k in set(have)|set(mine) if have.get(k)!=mine.get(k)}
M=[[a.replace("'",'’'),b.replace("'",'’'),[[n,x.replace("'",'’'),y.replace("'",'’')] for n,x,y in l]] for a,b,l in M]
names_=set(); models=[]
for d in sorted(os.listdir(f'{H}/../../public/first')):
    f=f'{H}/../../public/first/{d}/credits.json'; L=json.load(open(f)) if os.path.exists(f) else []
    for q in (L if isinstance(L,list) else [L]):
        if 'CC BY' in q.get('licence','') and (q['author'],q['title']) not in names_ and 'Cow: ' not in q['author']: names_.add((q['author'],q['title'])); models.append(f"“{q['title']}” by {q['author']}, {q['source_link'].replace('https://','')}")
thanks=['Models under CC BY 4.0 (creativecommons.org/licenses/by/4.0/), all changed for this game: '+'; '.join(models)+'.']
# every name a mission thanks must stand there
said=' '.join(t for d in os.listdir(f'{H}/../../src/first') if re.fullmatch(r'm\d+',d) and os.path.exists(f'{H}/../../src/first/{d}/index.ts') for t in re.findall(r"thanks: '([^']*)'",open(f'{H}/../../src/first/{d}/index.ts',encoding='utf8').read()))
for w in ('longtail','venik42','thedrone','Yevhenii_D','Josué Boisvert','DZs','muppe5','Jeffery Lopez','Carnegie','BlueMesh','Mateus Schwaab'): assert w not in said or any(w in m for m in models), w
print('models', len(models), [m[:60] for m in models])
cr=''.join(f'<p>{l}</p>' for l in r('credits.txt').strip().split('\n')+thanks)
esc=json.dumps(M,ensure_ascii=False).replace('</','<\\/')
h=open(f'{out}/index.html',encoding='utf8').read(); assert 'id="fr"' not in h and h.count('<body>')==1 and h.count('</title>')==1
U='https://turnwater.app/p/'+(sys.argv[3] if len(sys.argv)>3 else ''); head=f'<meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#07090c"><meta name="description" content="A shell comes for your home. You can stop it."><meta property="og:title" content="An Inch"><meta property="og:description" content="A shell comes for your home. You can stop it."><meta property="og:type" content="website"><meta property="og:image" content="{U}/front/card.jpg"><meta name="twitter:card" content="summary_large_image"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><style>'+r('front.css')+'</style>'
h=h.replace('</title>','</title>'+head,1)
page=r('front.html').replace('@@CREDITS@@',cr)+'<script>'+r('front.js').replace('@@MISSIONS@@',esc)+'</script>'
# before the game's own scripts, so that it is there at once
k=h.index('<script>',h.index('<div id="load">')); h=h[:k]+page+h[k:]
open(f'{out}/index.html','w',encoding='utf8').write(h); shutil.copytree(media,f'{out}/front',dirs_exist_ok=True); print('front page on', len(mine),'missions', len(h)//1000,'kB')
