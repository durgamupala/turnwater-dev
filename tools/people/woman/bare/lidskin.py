# lidskin.py : the upper lids in her own skin: its tone runs on from the skin round the eye, with the same fine grain, a little redder and darker towards the lashes, and a soft fold.
# (The painted fold was a thin dark line all round a flat patch, so a closed eye looked like a set-in shell.)
import person as W1,cv2,numpy as np
S_=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); B_=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
def oval(s,lid,yc,grow):   # 1 at the rim of the lid's place, less inside
    x0,x1,yt,yb=lid; yy,xx=np.mgrid[0:s,0:s].astype('f4')*2048/s; return np.sqrt(((xx-(x0+x1)/2)/((x1-x0)/2+grow))**2+((yy-yc)/np.where(yy<yc,yc-yt+grow,yb-yc+grow))**2),yy,xx
def grain(im,s):   # the fine grain of her cheek, laid in many soft overlapping pieces, so that no pattern repeats; only round the eyes
    f=s/2048; x0,x1,y0,y1=[int(v*f) for v in W1.GRAIN]; g=im[y0:y1,x0:x1].astype('f4'); g=g-B_(g,6*f); g-=g.mean((0,1)); n=int(44*f)//2*2; yy,xx=np.mgrid[0:n,0:n]-n/2+.5; w=np.exp(-(xx**2+yy**2)/(2*(n/5)**2)).astype('f4')[...,None]; o=np.zeros((s,s,3),'f4'); v=np.zeros((s,s,1),'f4'); rg=np.random.default_rng(6)
    for x_0,x_1,yt,yb in W1.LIDS:
        for y in range(int((yt-60)*f),int((yb+60)*f),n//3):
            for x in range(int((x_0-60)*f),int((x_1+60)*f),n//3): a,b=rg.integers(0,g.shape[0]-n),rg.integers(0,g.shape[1]-n); q=g[a:a+n,b:b+n]; q=q[:,::-1] if rg.random()<.5 else q; o[y:y+n,x:x+n]+=q*w; v[y:y+n,x:x+n]+=w*w
    return o/np.sqrt(np.maximum(v,1e-4))
def lidskin(im,k=1.):
    a=im.astype('f4'); s=im.shape[0]; f=s/2048; gr=grain(im,s)
    for lid in W1.LIDS:
        q,yy,xx=oval(s,lid,W1.LIDS_Y,0); L=B_(a,2*f).mean(2); src=((q>1.08)&(q<1.7)&(yy<W1.LIDS_Y+6)&(L>W1.SCALP+8)).astype('f4'); ws=[(B_(a*src[...,None],c*f),B_(src,c*f)[...,None]) for c in(11,26,60)]; fill=(ws[0][0]+ws[1][0]*.08+ws[2][0]*.01+1e-6*a)/(ws[0][1]+ws[1][1]*.08+ws[2][1]*.01+1e-6)
        t=np.clip((yy-lid[2])/(W1.LID_EDGE[W1.LIDS.index(lid)]-lid[2]),0,1.6)[...,None]; want=fill*(np.array([.90,.90,.92])-np.array([.11,.105,.06])*S_(t,.6,1.3)-np.array([.24,.24,.18])*np.exp(-((t-.12)/.13)**2))+gr*.8*(.45+.55*S_(np.abs(yy-W1.LID_EDGE[W1.LIDS.index(lid)]+10),12,26))[...,None]
        lo=B_(a,10*f); rb=((q>1.1)&(q<2.3)&(L>W1.SCALP-20)).astype('f4')*S_(np.abs(xx-(lid[0]+lid[1])/2)/((lid[1]-lid[0])/2),.75,1.0)*S_(yy,lid[2]-6,lid[2]+16)*(1-S_(yy,W1.LIDS_Y+30,W1.LIDS_Y+60))*(1-S_(q,1.7,2.3)); med=np.median(a[(q>1.3)&(q<2.2)&(L>W1.SCALP+20)],0); a=a*(1+((med*.96/np.maximum(lo,30)).clip(1,1.5)-1)*(B_(rb.astype('f4'),6*f)*.55)[...,None])   # the photo's shade beside an open eye is too dark beside a closed one
        m=(1-S_(q,1.0-.25*(yy<W1.LIDS_Y-40),1.25))*(1-S_(yy,W1.LIDS_Y+18,W1.LIDS_Y+46)); m=B_(m.astype('f4'),4*f)[...,None]*k; a=a*(1-m)+want*m; print('lid skin',fill[int(lid[2]*f),int((lid[0]+lid[1])/2*f)].round(0))
    return a.clip(0,255).astype('u1')
def lidflat(im,to):   # the same place in the relief and shine pictures: without the old fold, whose relief drew a pale thin ring on the closed lid, but with the grain of skin
    a=im.astype('f4'); s=im.shape[0]; f=s/2048.; gr=grain(im,s) if to[0]==255 else 0
    for lid in W1.LIDS_FLAT:
        q,yy,xx=oval(s,lid,W1.LIDS_FLAT_Y,14); m=B_((q<1).astype('f4'),9*f)[...,None]; a=a*(1-m)+(np.array(to,'f4')+gr*.7)*m
    return a.clip(0,255).astype('u1')
def hairedge(im,col,to,k=.85):   # where hair begins, the photo's painted hairs had stood in the relief and shone in the sun like wet plastic: flat and matt there, real hairs stand on it
    s=im.shape[0]; f=s/2048; c=cv2.resize(col,(s,s),interpolation=cv2.INTER_AREA).astype('f4').mean(2); d=(c<W1.DARK).astype('f4'); y0,y1,x0,x1=[int(v*f) for v in W1.BROWS]; yy=np.mgrid[0:s,0:s][0]; d[y0:int(1000*f),x0:x1]=0; d[int(1000*f):]=0
    d=cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((max(3,int(9*f))|1,)*2)); m=S_(B_(cv2.dilate(d,np.ones((int(27*f)|1,)*2)),9*f),.05,.8)[...,None]*k; return (im*(1-m)+np.array(to,'f4')*m).clip(0,255).astype('u1')
