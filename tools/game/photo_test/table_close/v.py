import sys; sys.path.insert(0,'/tmp/w10')
from pg import *
C={'a':(-1.95,1.6,-.35,-2.2,.76,1.0,52),'b':(-.9,1.5,.15,-2.1,.78,1.0,50),'c':(-3.0,1.5,-.05,-2.1,.78,1.05,50),'d':(-1.45,1.35,-.1,-2.25,.8,1.1,46)}
if __name__=='__main__':
    o=Image.new('RGB',(2080,960))
    for i,k in enumerate(C): a=shot(C[k]); a.save(f'/tmp/w11/{sys.argv[1]}_{k}.png'); o.paste(a.resize((520,960)),(520*i,0))
    o.save('/tmp/w11/z.jpg')
