from PIL import Image,ImageDraw,ImageFont
import glob
fp='/home/user/turnwater-dev/game/public/next/font/bc600.woff2'
from fontTools.ttLib import TTFont
f=TTFont(fp);f.flavor=None;f.save('/tmp/nav/bc.ttf')
F=lambda z:ImageFont.truetype('/tmp/nav/bc.ttf',z)
BG=(16,19,23);INK=(236,240,243);DIM=(160,170,178)
def ph(n,h,crop=None):
    i=Image.open(n).convert('RGB')
    i=i.resize((round(i.width*h/i.height),h),Image.LANCZOS);m=Image.new('L',i.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,i.width-1,i.height-1),34,fill=255)
    o=Image.new('RGB',(i.width+16,i.height+16),BG);ImageDraw.Draw(o).rounded_rectangle((0,0,o.width-1,o.height-1),42,fill=(52,58,65));o.paste(i,(8,8),m);return o
def sheet(name,title,sub,cols,H=1100):
    P=[(ph(n,H),c) for n,c in cols];W=sum(p.width for p,_ in P)+40*(len(P)+1);o=Image.new('RGB',(W,H+16+230),BG);d=ImageDraw.Draw(o);d.text((40,28),title,font=F(50),fill=INK);d.text((40,92),sub,font=F(30),fill=DIM);x=40
    for p,c in P:o.paste(p,(x,150));d.text((x+p.width/2,H+186),c,font=F(32),fill=INK,anchor='ma');x+=p.width+40
    o.save(name,quality=92)
sheet('/tmp/nav/s1.jpg','Why the way was missed, and the new way','Left: the game now. Right: the plan, on the real game picture.',[('now_after.jpg','Now: arrows hidden by the sandbags'),('now_wide.jpg','Now: one small pale arrow'),('ip_wide.jpg','Plan: a line of light to the place')])
sheet('/tmp/nav/s2.jpg','Finding the place without reading','The picture at the top slides as you turn. The loaf stands over the door you need.',[('ip_wide.jpg','Place on the right: turn right'),('ip_back.jpg','Loaf in the middle: walk'),('ip_door.jpg','The big button shows what it does')])
import os
if os.path.exists('gx_fight.jpg'):
    sheet('/tmp/nav/s3.jpg','Buttons on both kinds of phone','Clear of the camera at the top and of the swipe areas at the edges.',[('ip_fight.jpg','iPhone'),('gx_fight.jpg','Samsung Galaxy')])
    a=[ph(f'ls_{n}.jpg',640) for n in('back','fight')];o=Image.new('RGB',(a[0].width+80,2*a[0].height+230),BG);d=ImageDraw.Draw(o);d.text((40,28),'Phone held sideways',font=F(50),fill=INK);d.text((40,92),'The same buttons, and more of the street to see.',font=F(30),fill=DIM);o.paste(a[0],(40,150));o.paste(a[1],(40,190+a[0].height));o.save('/tmp/nav/s4.jpg',quality=92)
