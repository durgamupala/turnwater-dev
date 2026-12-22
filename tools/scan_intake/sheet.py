# compose contact sheets: 14 rows per page
import json,sys,os
from PIL import Image,ImageDraw
O=sys.argv[1]; R=json.load(open(O+'/rows.json')) if os.path.exists(O+'/rows.json') else None
if R is None: sys.exit('no rows')
keys=list(R); S=150
for p in range(0,len(keys),9):
    ks=keys[p:p+9]; W=Image.new('RGB',(S*12,(S+24)*len(ks)),(25,25,25)); d=ImageDraw.Draw(W)
    for j,k in enumerate(ks):
        y=j*(S+24); d.text((3,y+1),k,fill=(255,230,80))
        for i,z in enumerate(R[k][:12]):
            f=f'{O}/t/{z["src"]}_{z["uid"]}.jpg'
            if os.path.exists(f):
                im=Image.open(f); im.thumbnail((S-4,S-4)); W.paste(im,(i*S+2,y+24))
            tag=('C' if z.get('cap') else 'm')+('P' if z.get('pbr') else '')+(z['src'][:2] if z['src']!='sketchfab' else '')
            d.text((i*S+3,y+12),f'{i} {tag} {(z["faces"] or 0)//1000}k {z["name"][:14]}',fill=(200,200,200))
    W.save(f'{O}/page{p//9:02d}.jpg',quality=82)
print(len(keys))
