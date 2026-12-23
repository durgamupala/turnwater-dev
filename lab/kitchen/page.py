from PIL import Image,ImageDraw,ImageFilter,ImageFont
import random,math
import numpy as np
R=random.Random(3);W,H=1050,1500
def paper(seed):
    r=np.random.default_rng(seed);b=np.asarray(Image.fromarray(((r.normal(0,1,(9,7))*30+128).clip(0,255)).astype('u1')).resize((W,H),3),'f4')/255-.5;a=r.normal(0,1,(H,W))*.02
    return np.stack([(232+a*60+b*16),(219+a*60+b*20),(190+a*60+b*26)],-1).clip(0,255)
def ink(base,strokes,col,w,soft=1.,al=.9):
    L=Image.new('L',(W,H),0);d=ImageDraw.Draw(L)
    for p in strokes:
        q=[]
        for a,b in zip(p[:-1],p[1:]):
            k=max(2,int(math.hypot(b[0]-a[0],b[1]-a[1])/16));q+=[(a[0]+(b[0]-a[0])*i/k+R.gauss(0,2),a[1]+(b[1]-a[1])*i/k+R.gauss(0,2)) for i in range(k)]
        q.append(p[-1])
        for a,b in zip(q[:-1],q[1:]): x=max(2,int(w*R.uniform(.8,1.2)));d.line([a,b],fill=R.randint(185,255),width=x);d.ellipse([b[0]-x/2,b[1]-x/2,b[0]+x/2,b[1]+x/2],fill=R.randint(185,255))
    m=np.asarray(L.filter(ImageFilter.GaussianBlur(soft)),'f4')/255*al;return base*(1-m[...,None])+np.array(col)*m[...,None]
circ=lambda x,y,r,n=18:[(x+r*math.cos(t*2*math.pi/n),y+r*math.sin(t*2*math.pi/n)) for t in range(n+1)]
G=(38,37,44);P=paper(1);hill=[(40,900),(200,850),(400,700),(600,570),(770,550),(910,610),(1010,700)]
P=ink(P,[[(x,y),(x+30,y+46)] for x,y in ((60+i*30,930-max(0,i-4)*17+R.randint(0,60)) for i in range(26))],(70,130,60),13,2,.75)
P=ink(P,[hill],G,14)
P=ink(P,[circ(720,480,52),circ(720,480,9),[(668,480),(772,480)],[(720,428),(720,532)],[(752,455),(590,400),(582,424),(734,494)],[(765,500),(890,560)]],G,13)
k=[(330,90),(450,240),(345,440),(225,245)]
P=ink(P,[[(k[0][0]+(k[3][0]-k[0][0])*t+R.gauss(0,5),k[0][1]+(k[3][1]-k[0][1])*t),(k[1][0]+(k[2][0]-k[1][0])*t+R.gauss(0,5),k[1][1]+(k[2][1]-k[1][1])*t)] for t in np.linspace(0,1,17)],(205,24,16),20,1.8,.92)
P=ink(P,[k+[k[0]],[k[0],k[2]],[k[3],k[1]]],(60,14,14),11)
P=ink(P,[[(345,440),(380,520),(340,590),(400,650),(470,600),(530,480),(590,500)]],(180,24,18),9)
P=ink(P,[circ(560,470,26),[(560,496),(560,580)],[(520,540),(560,515),(606,490)],[(560,580),(535,622)],[(560,580),(588,610)]],G,12)
P=ink(P,[[(110,850),(110,700),(215,620),(320,700),(320,775)],[(180,830),(180,750),(230,750),(230,815)]],G,12)
# a child's own writing: every letter set a little differently, and pressed harder here and there
FN='/tmp/lab/fontdl/schoolbell/package/files/schoolbell-latin-400-normal.woff';B=(30,34,84)
def write(base,lines,x0,y0,size,step):
    L=Image.new('L',(W,H),0);r=random.Random(8)
    for n,t in enumerate(lines):
        x=x0+r.randint(-12,14);y=y0+n*step
        for c in t:
            f=ImageFont.truetype(FN,int(size*r.uniform(.95,1.06)));G_=Image.new('L',(220,260),0);ImageDraw.Draw(G_).text((60,50),c,font=f,fill=r.randint(205,255),stroke_width=1);G_=G_.rotate(r.uniform(-5,5),3,center=(80,120));L.paste(G_,(int(x)-60,int(y+r.uniform(-5,5)+n*2)-50),G_);x+=f.getlength(c)*1.04
    a=np.random.default_rng(4).normal(0,1,(H//3,W//3));a=np.asarray(Image.fromarray((a*40+200).clip(0,255).astype('u1')).resize((W,H),3),'f4')/255
    m=np.asarray(L.filter(ImageFilter.GaussianBlur(1.1)),'f4')/255*(.55+.42*a);return base*(1-m[...,None])+np.array(B)*m[...,None]
P=write(P,['There is a girl on','our hill. She has','a red kite.'],75,1010,122,142);Image.fromarray(P.clip(0,255).astype('u1')).save('/tmp/lab/kitchen/page1.png')
Q=write(paper(2),['I waved.','','She waved','back.'],110,150,122,150);Image.fromarray(Q.clip(0,255).astype('u1')).save('/tmp/lab/kitchen/page2.png')
