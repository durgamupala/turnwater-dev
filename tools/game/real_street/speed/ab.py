import sys,glob,numpy as np;from PIL import Image
d,a,b=sys.argv[1:4]; rows=[]
for f in sorted(glob.glob(f'{d}/*_{a}.png')):
    x,y=[Image.open(q).convert('RGB') for q in (f,f.replace(f'_{a}.',f'_{b}.'))]; A,B=[np.asarray(i).astype(int) for i in (x,y)]; e=abs(A-B).max(-1); print(f.split('/')[-1][:-4],'mean %.2f p99 %d over12 %.2f%%'%(e.mean(),np.percentile(e,99),(e>12).mean()*100)); c=Image.new('RGB',(x.width,x.height*2)); c.paste(x,(0,0)); c.paste(y,(0,x.height)); rows.append(c)
o=Image.new('RGB',(sum(r.width for r in rows),rows[0].height)); k=0
for r in rows: o.paste(r,(k,0)); k+=r.width
o.save(f'{d}/sheet.jpg',quality=92)
