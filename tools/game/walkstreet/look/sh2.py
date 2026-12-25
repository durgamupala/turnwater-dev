import sys
from PIL import Image
o=sys.argv[1];c=int(sys.argv[2]);w=int(sys.argv[3]);f=[Image.open(x).convert('RGB') for x in sys.argv[4:]];h=round(w*f[0].height/f[0].width);S=Image.new('RGB',(w*c,h*(-(-len(f)//c))))
for i,m in enumerate(f):S.paste(m.resize((w,h)),(i%c*w,i//c*h))
S.save(o,quality=88)
