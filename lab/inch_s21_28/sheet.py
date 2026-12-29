import sys
from PIL import Image
f=sys.argv[1:];c=min(6,len(f));r=(len(f)+c-1)//c
w=Image.new('RGB',(300*c,650*r))
for i,n in enumerate(f): w.paste(Image.open('/tmp/shots/'+n+'.jpg').resize((300,650)),((i%c)*300,(i//c)*650))
w.save('/tmp/a.jpg',quality=80)
