import sys
from PIL import Image
o,c=sys.argv[1],int(sys.argv[2]); F=sys.argv[3:]
s=Image.new('RGB',(c*480,((len(F)+c-1)//c)*600))
for i,n in enumerate(F):
    im=Image.open(n).convert('RGB'); im.thumbnail((480,600)); s.paste(im,(i%c*480,i//c*600))
s.save(o,quality=90)
