# numbered, shuffled pictures for a blind reviewer
import sys,random,json; from PIL import Image
out,seed,*f=sys.argv[1:]; random.seed(int(seed)); random.shuffle(f); K={}
for i,p in enumerate(f):
    im=Image.open(p).convert('RGB'); w,h=im.size; k=max(786/w,1478/h) if w/h>786/1478 else 786/w; im=im.resize((round(w*k),round(h*k)),Image.LANCZOS); w,h=im.size; x,y=(w-786)//2,(h-1478)//2; im.crop((x,y,x+786,y+1478)).save(f'{out}/{chr(65+i)}.jpg',quality=93); K[chr(65+i)]=p
json.dump(K,open(out+'_key.json','w'))
