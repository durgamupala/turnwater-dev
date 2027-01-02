# contact sheet: python3 lab/front/sheet.py OUT.jpg WIDTH COLS files...
import sys
from PIL import Image, ImageDraw
o,w,c=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); F=sys.argv[4:]
im=[Image.open(f).convert('RGB') for f in F]; h=round(w*im[0].height/im[0].width)
s=Image.new('RGB',(w*c,h*-(-len(im)//c)))
for i,(f,m) in enumerate(zip(F,im)):
    m=m.resize((w,h),3); d=ImageDraw.Draw(m); t=f.split('/')[-1][:-4]; d.rectangle((0,0,7*len(t),12),fill=0); d.text((2,1),t,fill=(255,255,0)); s.paste(m,(i%c*w,i//c*h))
s.save(o,quality=85)
