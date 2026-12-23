# what Pia writes and draws on the empty page, one page for each evening. Out: nights/n1..n8.png, how much light each spot of the page lets through (255 = clean paper)
import os,sys
src=open('/tmp/lab/kitchen/page.py').read();exec(src[:src.index("G=(38,37,44)")]);exec(src[src.index("FN="):src.index("P=write(P")])
G=(38,37,44);RED=(205,24,16);os.makedirs('/tmp/lab/kitchen/nights',exist_ok=True);WHITE=np.full((H,W,3),255.)
J=lambda s=5:R.gauss(0,s)
def hatch(b,x0,y0,x1,y1,col,n,w=13,al=.8,slant=30): return ink(b,[[(x0+(x1-x0)*t+J(),y0+J()),(x0+(x1-x0)*t+slant+J(),y1+J())] for t in np.linspace(0,1,n)],col,w,2,al)
def box(x0,y0,x1,y1): return [(x0,y0),(x1,y0+J(4)),(x1+J(4),y1),(x0+J(4),y1),(x0,y0)]
def man(x,y,s=1.,arm=0): return [circ(x,y-120*s,26*s),[(x,y-94*s),(x,y)],[(x-44*s,y-50*s-arm*s),(x,y-72*s),(x+44*s,y-50*s+arm*s)],[(x,y),(x-28*s,y+58*s)],[(x,y),(x+30*s,y+56*s)]]
def n1(b):      # her kite on the window
    b=hatch(b,250,140,770,600,(60,74,120),15,16,.45,40);b=ink(b,[box(220,110,820,640),[(520,110),(520,640)],[(220,370),(820,375)],[(180,655),(860,660)]],G,15)
    k=[(610,250),(720,360),(660,560),(545,390)];b=ink(b,[[(k[0][0]+(k[3][0]-k[0][0])*t+J(),k[0][1]+(k[3][1]-k[0][1])*t),(k[1][0]+(k[2][0]-k[1][0])*t+J(),k[1][1]+(k[2][1]-k[1][1])*t)] for t in np.linspace(0,1,15)],RED,22,1.6,.95);b=ink(b,[k+[k[0]],[k[0],k[2]],[k[3],k[1]]],(60,14,14),11);return ink(b,[[(660,560),(690,610),(650,650),(700,700)]],RED,9),['Her kite is on our','window. I have not','touched it.']
def n2(b):      # the train on the bridge
    b=ink(b,[[(60,520),(1000,520)],[(60,548),(1000,548)],[(190,548),(150,760)],[(190,548),(240,760)],[(520,548),(480,770)],[(520,548),(570,770)],[(850,548),(810,760)],[(850,548),(900,760)]],G,13)
    b=ink(b,[box(110,380,350,490),box(380,380,620,490),box(650,360,880,490),box(810,280,880,360),circ(170,505,22),circ(290,505,22),circ(440,505,22),circ(560,505,22),circ(710,500,26),circ(820,500,26)],G,13)
    b=ink(b,[box(x,405,x+44,450) for x in(140,215,290,410,485,560,690)],(214,150,20),22,1.8,.9);b=ink(b,[circ(840-i*70,230-i*26,34+i*12,14) for i in range(4)],(110,110,118),9,2,.6);return ink(b,[[(60,790),(250,770),(480,795),(720,772),(1000,790)]],(60,84,150),12),['The train had all','its lights on.','I counted seven.']
def n3(b):      # two plates, one empty chair
    b=ink(b,[[(150,470),(900,470)],[(150,500),(900,500)],[(210,500),(190,760)],[(840,500),(860,760)],circ(340,440,60,20),circ(700,440,60,20)],G,14);b=ink(b,[[(330,300),(330,250),(360,220)],[(355,300),(350,262),(385,240)]],(120,120,126),9,2,.6)
    b=ink(b,man(110,560,1.25)[:4],G,14);return ink(b,[[(930,330),(940,620)],[(930,620),(1010,625)],[(1010,625),(1012,770)],[(940,620),(935,770)],[(930,330),(965,325)],[(965,325),(972,620)]],G,14),['He put out two','plates again.','We let him.']
def n3b(b):     # the knock at the door
    b=hatch(b,390,180,650,720,(120,74,40),12,17,.6,14);b=ink(b,[box(370,150,690,740),circ(645,460,14),[(300,740),(780,745)]],G,15);b=ink(b,[[(740,330),(800,300)],[(750,400),(830,400)],[(740,470),(800,505)]],RED,14);return b,['They knocked at','our door. We did','not open it.']
def n4(b):      # all of them, and one small house
    r=random.Random(5);b=ink(b,[[(x+J(9),y+J(6)),(x+J(9),y+34)] for y in(210,275,340,405) for x in range(110,980,46)],RED,15,1.6,.85);b=ink(b,[circ(x+J(6),y-14+J(4),8,8) for y in(210,275,340,405) for x in range(110,980,46)],G,8)
    return ink(b,[[(440,760),(440,640),(530,560),(620,640),(620,760),(440,760)],box(505,680,555,760),[(330,770),(740,770)],[(340,600),(400,590)],[(660,590),(720,602)]],G,15),['All of them came.','We are still here.']
def n5(b):      # a shop, half of it gone
    b=ink(b,[[(230,760),(230,330)],[(210,330),(560,330)],[(230,430),(540,432)],box(270,480,480,640),[(300,560),(330,535),(370,560)],[(390,560),(420,535),(455,560)]],G,14);b=hatch(b,235,340,520,425,(190,120,30),9,20,.8,10)
    d=[];P_=[(560,330),(850,330),(850,760),(620,760),(620,500),(740,500),(740,760)]
    for a,c in zip(P_,P_[1:]):
        n=int(math.hypot(c[0]-a[0],c[1]-a[1])/52)
        for i in range(0,n,2): d.append([(a[0]+(c[0]-a[0])*i/n+J(3),a[1]+(c[1]-a[1])*i/n+J(3)),(a[0]+(c[0]-a[0])*(i+.6)/n,a[1]+(c[1]-a[1])*(i+.6)/n)])
    return ink(b,d,(150,148,146),9,2.4,.5),['There was a bakery','here. I can still','smell the bread.']
def n6(b):      # a paper with a girl on it
    b=ink(b,[box(280,130,780,740),circ(530,150,12)],G,15);b=ink(b,[circ(530,360,95,22),[(435,350),(420,470)],[(625,350),(642,470)],[(430,330),(480,280),(580,275),(630,330)],circ(495,350,7,8),circ(565,350,7,8),[(500,405),(530,415),(562,404)],[(440,560),(530,470),(620,560)]],G,13)
    return ink(b,[[(340,630),(720,628)],[(340,680),(640,684)]],RED,13),['They have a paper','with my name on.']
def n7(b):      # the clock tower and the voice
    b=ink(b,[[(400,770),(400,290),(530,130),(660,290),(660,770)],[(380,290),(680,290)],circ(530,400,82,24),[(530,400),(530,340)],[(530,400),(575,425)],box(490,650,570,770),[(280,775),(790,772)]],G,15)
    return ink(b,[[(730+i*52,250-i*30),(765+i*60,330),(730+i*52,410+i*30)] for i in range(4)],RED,14),['It is only where I','hear her best.']
def n8(b):      # a light left on
    b=ink(b,[box(300,150,760,640),[(530,150),(530,640)],[(300,390),(760,395)],[(260,655),(800,660)]],G,15);b=ink(b,[[(410,630),(412,520),(450,520),(452,630)]],G,12);b=ink(b,[[(431,515),(415,480),(431,440),(447,480),(431,515)]],(226,150,20),16);return ink(b,[[(431+math.cos(a)*62,470+math.sin(a)*62),(431+math.cos(a)*92,470+math.sin(a)*92)] for a in np.linspace(3.3,6.1,6)],(226,150,20),10,2,.8),['I left a light on','for her.']
if __name__=='__main__':
    T=[]
    for f in(n1,n2,n3,n3b,n4,n5,n6,n7,n8):
        b,t=f(WHITE.copy());b=write(b,t,85,860 if len(t)<3 else 830,108,140);i=Image.fromarray(b.clip(0,255).astype('u1'));i.save(f'/tmp/lab/kitchen/nights/{f.__name__}.png');T.append(i.resize((350,500)))
    o=Image.new('RGB',(5*360,2*510),(120,110,90))
    for k,i in enumerate(T): o.paste(i,(k%5*360,k//5*510))
    o.save('/tmp/lab/kitchen/y.png')
