# retex_index.py <nrm> : collects bake logs (tmp/rt/bake.log lines "id mat texels seen s gain r g b") into public/tex/retex/index.json
import json,re,shutil,os
O='/tmp/lab/out/e_generate/tmp/rt/'; D='/tmp/lab/e_generate/game/public/tex/retex/'; os.makedirs(D,exist_ok=True); out={}
NRM={'wild_goat':.35}
for l in open(O+'bake.log'):
    m=re.match(r'(\S+) (.+) texels seen (\S+) gain (\S+) (\S+) (\S+)',l)
    if not m or float(m[3])<.03: continue
    k=re.sub(r'\W+','_',m[2]); f=f'{m[1]}__{k}.jpg'; shutil.copy(O+'baked/'+f,D+f); out.setdefault(m[1],{})[k]=dict(file=f,gain=[float(m[i]) for i in (4,5,6)],nrm=NRM.get(m[1],.8))
json.dump(out,open(D+'index.json','w'),indent=1)
