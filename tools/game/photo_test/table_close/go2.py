import sys; sys.path.insert(0,'/tmp/w10')
from pg import *
g,f=sys.argv[1:3]; print(js(open('/tmp/w11/page2.js').read().replace('FGAIN',f).replace('GAIN',g)))
C={'p':(-2.2,1.62,2.3,-2.2,1.5,4.2,58),'t':(-1.75,1.6,-.55,-2.25,1.15,2.6,58),'f':(-4.1,1.25,-2.0,-5.6,.55,-2.3,48),'h':(-3.2,1.6,-.9,-5.6,.8,-2.35,55)}
o=Image.new('RGB',(2080,960))
for i,k in enumerate(C): a=shot(C[k]); a.save(f'/tmp/w11/R_{k}.png'); o.paste(a.resize((520,960)),(520*i,0))
o.save('/tmp/w11/z.jpg')
