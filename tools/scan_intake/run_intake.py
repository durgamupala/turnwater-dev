# run_intake.py [ids]: writes the spec (catalog size + budget + credit) and runs intake.mjs; times each item
import json,subprocess,sys,time,os
T='/tmp/lab/out/b_scans/tmp/'; P=json.load(open(T+'picks.json')); OV=json.load(open(T+'recipe.json'))
for k in sys.argv[1:] or OV:
    p=P[k]; o=OV[k]; lic='CC0' if p['lic'].startswith('CC0') else 'CC-BY'
    s=dict(o,id='scan_'+k,**{'in':T+f'raw/{k}.glb','out':T+f'out/scan_{k}.glb'},src=dict(title=p['name'],author=p['by'],licence=lic,url='https://sketchfab.com/3d-models/'+p['uid'],library='TexVerse/Objaverse on Hugging Face'))
    json.dump(s,open(T+f'specs/{k}.json','w')); t=time.time()
    r=subprocess.run(['node','--max-old-space-size=6000',T+'../code/intake.mjs',T+f'specs/{k}.json'],capture_output=True,text=True)
    if r.returncode: print(k,'FAIL',r.stderr[-600:]); continue
    d=json.loads(r.stdout.strip().split('\n')[-1]); bad=[g for g,v in d['gates'].items() if not v]
    print(k,f"{time.time()-t:.0f}s",'src',d['src_tris'],'lods',d['lods'],'size',d['size_m'],'err',d['err0'],f"{d['bytes']//1024}KB vram {d['vram_mb']}MB draws {d['draws']} isl {d['islands']} crumbs {d['crumb_tris_removed']} up/down {d['up_down']} up/side {d['up_side']} alb {d['albedo']} blk {d['black']}",'BAD:'+','.join(bad) if bad else 'gates ok',d['notes'])
