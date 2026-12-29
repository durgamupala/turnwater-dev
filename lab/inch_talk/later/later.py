"""later.py: gathers all later lines into lab/inch_talk/later/lines.json and writes jobs. later.py jobs OUT [scene prefixes...]"""
import json, re, os, sys
P='/mnt/project-files/turnwater/an_inch/talk/'; H='/home/user/turnwater-dev/lab/inch_talk/later/'; os.makedirs(H,exist_ok=True)
ALL={}
def norm(w): return {'jonas':'jonas','x_jonas':'jonas'}.get(w,w)
if os.path.isdir('/tmp/br') and os.path.isdir(P):
    for f,d in (('s08_14','s08_14'),('s15_20','s15_20'),('s21_28','s21_28'),('last','s29_end')):   # what the scenes really say, out of their code; the other languages from the code or from the builder's file
        C=json.load(open(f'/tmp/br/{f}.json'))['lines']; T=json.load(open(P+d+'/lines.json'))
        for k,v in C.items():
            t=T.get(k,{}); ALL[k]={**(({x:t[x] for x in t if len(x)==2}) if t.get('en')==v['en'] or f=='s08_14' else {}),**v.get('in',{}),'who':v['who'],'en':v['en']}
            if t and t.get('en')!=v['en']: print('differs',k,'|',v['en'],'|',t.get('en'))
    json.dump(ALL,open(H+'lines.json','w'),ensure_ascii=False,indent=1)
else: ALL.update(json.load(open(H+'lines.json')))   # on another computer: as gathered here
G=lambda k: 's08_14' if re.match(r'S(8|9|10|11|12|13|14)\.',k) else 's15_20' if re.match(r'S(15|16|17|18|19|20)\.',k) else 's21_28' if re.match(r'S2[1-8]',k) else 's29_end'
REF={'x_child':'boy','x_jonas':'jonas','x_general':'general','x_nora':'nora','x_boy':'boy','x_oldman':'oldman','x_leo':'leo','leo':'leo','x_lina':'lina','lina':'lina','x_victor':'victor','x_rosa':'rosa','x_doctor':'doctor','x_cook':'cook','x_oldwoman':'oldwoman','x_nurse':'nurse','x_nurse2':'nurse2','x_guard':'guard3','x_guard1':'guard1','x_guard2':'guard2','x_guard3':'guard3','x_w1':'woman3','x_w2':'man3','x_w3':'nurse2','x_names':'armbands','x_l1':'man3','x_l2':'woman3','x_landlady':'ladder1','x_mother':'ladder2','x_cards1':'oldman','x_cards2':'brandt','x_leg':'man3','x_boots1':'guard2','x_boots2':'guard2','x_gunboy':'jonas','x_crowd1':'ladder1','x_crowd2':'man3','x_crowd3':'oldman','x_crowd4':'guard1','x_gate':'oldwoman','x_halden':'guard2','x_belmar':'guard1','x_flour':'ladder1','x_washer':'brandt','x_captain':'victor','x_woman':'woman3','x_man':'man3','x_bearer':'armbands'}
def ref(who): return REF.get(who,who)
if __name__=='__main__':
    miss={}; J=[]; N=int(os.environ.get('TAKES','1'))
    for k,v in ALL.items():
        if k in('S25.you.2','S23.maia.4'): continue
        r=ref(v['who']); f=f'/tmp/vox/ref/{r}.wav'
        if not os.path.exists(f): miss[r]=miss.get(r,0)+1; continue
        if len(sys.argv)>3 and not any(k.startswith(p) for p in sys.argv[3:]): continue
        for n in range(1,N+1):
            o=f'/tmp/vox/raw/later_en/{k}_{n}.wav'
            if not os.path.exists(o): J.append(dict(lang='en',ref=f,text=re.sub('[«»“”"]','',v['en']).replace('’',"'"),out=o,seed=n*11+len(k),temp=.75))
    late=lambda j: ('S24.adam.n' in j['out'])*2+any('/'+s in j['out'] for s in ('S29','S30','S31'))*1; J.sort(key=late)
    if len(sys.argv)>2: json.dump(J,open(sys.argv[2],'w'),ensure_ascii=False)
    print(len(ALL),'lines',len(J),'jobs; voices missing:',miss,'letters',sum(len(j['text']) for j in J))
