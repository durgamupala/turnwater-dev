# Owner review images (13 Dec): one item per image, OURS on top + 2 REAL below, from photo_ref OWNER_*.jpg sheets.
# Usage: python3 owner_review.py '{"item_id": "Label"}'  (reads /tmp/rev_L.json: [id, realness, verdict, owner_sheet, job])
import json,sys,numpy as np
from PIL import Image,ImageDraw,ImageFont
L={x[0]:x for x in json.load(open('/tmp/rev_L.json'))}
NAMES=json.loads(sys.argv[1])
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34); f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',26)
except Exception: F=f2=ImageFont.load_default()
for iid,label in NAMES.items():
  _,z,v,ow,job=L[iid]
  import os as _o; pj=json.load(open(_o.path.join(_o.path.dirname(ow),'photo_ref.json')))[iid]; stem=_o.path.basename(ow)[len('OWNER_%s_'%iid):-4]
  src=next((r['render'].replace('/workspace/results/','') for r in pj['renders'] if _o.path.splitext(_o.path.basename(r['render']))[0]==stem),'?')
  if 'control' in src or 'real' in _o.path.basename(src): print('CONTROL?',iid,src); continue
  im=Image.open(ow).convert('RGB'); a=np.asarray(im).astype(int)
  bg=(np.abs(a-a[2,2]).sum(-1)<20).all(0)   # columns that are pure background
  cols=[];x=0;W=a.shape[1]
  while x<W:
    if not bg[x]:
      s=x
      while x<W and not bg[x]: x+=1
      if x-s>40: cols.append((s,x))
    x+=1
  rows=(~(np.abs(a-a[2,2]).sum(-1)<20)).any(1); ys=np.where(rows)[0]
  P=[im.crop((s,ys.min(),e,ys.max()+1)) for s,e in cols]
  if len(P)!=3: print('SPLIT?',iid,len(P)); continue
  Wd=1080; o=P[0].copy(); o=o.resize((Wd,int(o.height*Wd/o.width)))
  h2=min(int(p.height*(Wd//2-6)/p.width) for p in P[1:])
  r=[p.resize((Wd//2-6,int(p.height*(Wd//2-6)/p.width))) for p in P[1:]]; h2=max(x.height for x in r)
  cap=150; c=Image.new('RGB',(Wd,cap+o.height+12+h2),'white'); d=ImageDraw.Draw(c)
  d.text((20,14),label,fill='black',font=F)
  d.text((20,62),'Auto photo check: %s  (realness %.1f)'%('passes' if v=='PASS' else 'fails',z),fill=(90,90,90),font=f2)
  d.text((20,104),'Ours: '+src[-70:],fill=(120,120,120),font=f2)
  c.paste(o,(0,cap)); y=cap+o.height+12; c.paste(r[0],(0,y)); c.paste(r[1],(Wd//2+6,y))
  c.save('/mnt/project-files/turnwater/review/%s.jpg'%iid,quality=86); print('ok',iid,c.size)
