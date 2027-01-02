"""the chosen lettering, made ready for the opening page, the link picture and the trailer"""
from PIL import Image
import numpy as np
m=110
def fit(n,w):
    l=Image.open(n);k=w/(l.width-2*m);return l.resize((round(l.width*k),round(l.height*k)),Image.LANCZOS),m*k
for n,o in (('two.png','name'),('two_line.png','name_line')):
    l=Image.open(n);k=1300/l.width;l.resize((1300,round(l.height*k)),Image.LANCZOS).save(f'out/{o}.webp',quality=90);print(o,'edge',round(100*m/l.width,2),'% of width')
c=Image.open('../title.webp').convert('RGB').resize((1200,675)).crop((0,22,1200,652))
g=np.asarray(c,float);yy,xx=np.mgrid[0:630,0:1200];d=1-.42*np.exp(-((xx-600)/470)**4-((yy-300)/250)**4)
c=Image.fromarray((g*d[...,None]).astype('uint8'));q,e=fit('two.png',740);c.paste(q,(round(600-q.width/2),round(80-e)),q);c.save('out/card.jpg',quality=88)
c=Image.new('RGBA',(1280,720));q,e=fit('two_line.png',640);c.alpha_composite(q,(round(640-q.width/2),round(.735*720-q.height/2)));c.save('out/trailer_end_1280x720.png')
