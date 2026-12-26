import re,io
src=open('leaves.py').read(); exec(src[:src.index("c,al,m=cut('cb0.png'")])
import random
def pic(f,th,box=None):
    c,al,m=cut(f,th); im=Image.fromarray(np.dstack([np.clip(c,0,255),al*255]).astype('uint8'),'RGBA')
    return im.crop(box or im.getchannel('A').getbbox())
def put(o,s,xy,scale,rot,k,piv=(.5,1.0),flip=False,shade=True):
    if flip: s=s.transpose(Image.FLIP_LEFT_RIGHT)
    w,h=int(s.width*scale),int(s.height*scale); s=s.resize((w,h),Image.LANCZOS); D=int(2.3*max(w,h)); c=Image.new('RGBA',(D,D),(0,0,0,0)); c.paste(s,(int(D/2-w*piv[0]),int(D/2-h*piv[1]))); c=c.rotate(rot,Image.BICUBIC)
    a=np.asarray(c).astype(np.float32); al=a[...,3]/255
    x0,y0=int(xy[0]-D/2),int(xy[1]-D/2); H,W=o.shape[:2]; X0,Y0,X1,Y1=max(0,x0),max(0,y0),min(W,x0+D),min(H,y0+D); q=(slice(Y0-y0,Y1-y0),slice(X0-x0,X1-x0)); d=(slice(Y0,Y1),slice(X0,X1))
    if shade: # what lies in front keeps the light from what lies behind
        s2=nd.shift(nd.gaussian_filter(al,7*scale*3),(9,5),order=0); o[d][...,:3]*=1-.55*s2[q][...,None]
    A=al[q][...,None]; o[d][...,:3]=o[d][...,:3]*(1-A)+a[q][...,:3]*k*A; o[d][...,3:]=np.maximum(o[d][...,3:],A*255)
def done(o,name,target,box=None):
    im=Image.fromarray(np.clip(o,0,255).astype('uint8'),'RGBA'); im=im.crop(box or im.getchannel('A').getbbox()).resize((512,512),Image.LANCZOS); a=np.asarray(im).astype(np.float32); w=a[...,3]>128; g=target/(a[w][:,:3]@np.array([.3,.6,.1])).mean(); rgb=np.clip(a[...,:3]*g,0,255)
    i=nd.distance_transform_edt(~w,return_distances=False,return_indices=True); rgb=np.where(w[...,None],rgb,rgb[i[0],i[1]]); Image.fromarray(np.dstack([rgb,a[...,3]]).astype('uint8'),'RGBA').save(O+name+'.webp',quality=88); print(name,round(w.mean(),2))
random.seed(5); ap=pic('br0.png',46); li=pic('br1.png',46); print(ap.size,li.size)
for nm,kinds,seed in (('bough',[ap,ap,ap,li],5),('bough2',[li,ap],9)):
    random.seed(seed); o=np.zeros((1100,1100,4),np.float32); from PIL import ImageDraw
    wood=Image.new('RGBA',(1100,1100),(0,0,0,0)); q=ImageDraw.Draw(wood); P=[]
    for t in range(9 if nm=='bough' else 11):
        f=(t+.5)/(9 if nm=='bough' else 11); y=1040-f*640; e=(-1 if t%2 else 1); a=e*(62-34*f+random.uniform(-9,9)); L=(250-110*f)*random.uniform(.6,1.1)*(1 if t%3 else .55); x=550+40*np.sin(f*4+seed); r=np.radians(a); P.append((x+np.sin(r)*L,y-np.cos(r)*L,a,f)); q.line((x,y,P[-1][0],P[-1][1]),fill=(74,60,46,255),width=6)
    q.line([(550+40*np.sin(f*4+seed),1040-f*720) for f in np.linspace(-.08,1,30)],fill=(80,64,50,255),width=10); P.append((550+40*np.sin(4+seed),330,random.uniform(-8,8),1)); pass  # no bare wood: seen small it broke up into needles
    for back in (1,0):
        for i,(x,y,a,f) in enumerate(P):
            if back and random.random()<.25: continue
            put(o,kinds[(i+back)%len(kinds)],(x+random.uniform(-30,30)*back,y+random.uniform(-20,20)),random.uniform(.30,.40)*(1 if kinds[(i+back)%len(kinds)] is ap else .95),-a+random.uniform(-14,14)+back*random.uniform(-40,40),.52 if back else random.uniform(.85,1.12),flip=random.random()<.5)
    done(o,nm,150)
iv=pic('im0.png',40); cu=pic('im1.png',44,(0,0,1024,960)); random.seed(3); o=np.zeros((1200,1200,4),np.float32)
S=[(random.gauss(600,190),random.gauss(600,200)) for _ in range(15)]
for i,(x,y) in enumerate(S): put(o,iv,(x,y),random.uniform(.26,.40),random.uniform(-35,35),.55+.55*i/14*random.uniform(.85,1.1),piv=(.5,.5),flip=i%2>0)
done(o,'ivymat',138)
o=np.zeros((960,1024,4),np.float32); o[:]=np.asarray(cu); done(o,'ivyfall',138,(0,0,1024,960))
s=Image.new('RGB',(2048,512),(137,153,170))
for i,n in enumerate(['bough','bough2','ivymat','ivyfall']): q=Image.open(O+n+'.webp'); s.paste(q,(i*512,0),q)
s.save('/tmp/w5/st/z1.jpg')
