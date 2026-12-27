import subprocess,json,pickle,os,sys; from splat import *; from views import V,MASK,P
HIDE='''(()=>{const F=__foot;let k=0;F.scene.traverse(o=>{if(!o.isMesh)return;const m=Array.isArray(o.material)?o.material[0]:o.material;if(/arrow|hint|__glass_/i.test(o.name)||(m.isMeshPhysicalMaterial&&m.transmission>0)){o.visible=false;k++}});return k})()'''
S=pickle.load(open('S.pkl','rb')) if os.path.exists('S.pkl') and 'new' not in sys.argv else state()
js(SETUP); print('hidden',js(HIDE)); light('light_day.png',26); write(S)
for k in [a for a in sys.argv[1:] if a!='new']:
    b=shot(V[k]); b.save(f'b_{k}.png'); b.resize((768,1376),Image.LANCZOS).save(f'i_{k}.png')
    if not os.path.exists(f'ed/e_{k}.png') or os.environ.get('REDO'):
        json.dump([[f'c_{k}_{n}','p-image-edit',f'i_{k}.png',P[k],n] for n in (21,22,24)],open('j.json','w')); print(subprocess.run(['python3','/tmp/w9/ed.py','j.json'],capture_output=True,text=True).stdout)
        B=lin(b); best=[]
        for n in (21,22,24):
            f=f'ed/c_{k}_{n}.png'
            if not os.path.exists(f): continue
            l=np.log2((lin(Image.open(f).convert('RGB').resize((780,1440)))+.004)/(B+.004)).mean(-1); lo=np.abs(gaussian_filter(l,5)-np.median(l)); best.append((float((lo>.9).mean()),f))
        print(sorted(best)); os.replace(sorted(best)[0][1],f'ed/e_{k}.png')
    e=Image.open(f'ed/e_{k}.png').convert('RGB'); print(k,splat(S,V[k],b,e,mask=MASK.get(k,())),'added',S.pop('added')); write(S); a=shot(V[k]); splat(S,V[k],a,e,fix=True,mask=MASK.get(k,())); S.pop('added'); write(S); a=shot(V[k])
    o=Image.new('RGB',(1950,1200)); [o.paste(x.resize((650,1200)),(650*i,0)) for i,x in enumerate((b,e,a))]; o.save(f'z_{k}.jpg',quality=92); pickle.dump(S,open('S.pkl','wb'))
