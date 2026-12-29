# lidskin.py : the upper lids in the colour of her own skin, with a soft crease. The painted crease was a dark line all round a brown patch, and a closed eye looked like a set-in shell
import person as W1,cv2,numpy as np
def lidskin(im,k=.72):
    a=im.astype('f4'); s=im.shape[0]; low=cv2.GaussianBlur(a,(0,0),2.5); yy,xx=np.mgrid[0:s,0:s].astype('f4')
    for x0,x1,yt,yb in W1.LIDS:
        cx=(x0+x1)/2; rx=(x1-x0)/2; yc=float(W1.LIDS_Y); ry=np.where(yy<yc,yc-yt,yb-yc); q=((xx-cx)/rx)**2+((yy-yc)/ry)**2; m=cv2.GaussianBlur((q<1).astype('f4'),(0,0),7)
        ring=(q>1.15)&(q<1.55)&(yy<yc+20)&(low.mean(2)>95); c=np.median(low[ring],0)*.95; t=np.clip((yy-yt)/(yb-yt),0,1)[...,None]; want=c*(1-.13*np.exp(-((t-.12)/.10)**2)-.16*np.clip((t-.62)/.3,0,1)); g=(want/np.maximum(low,20)).clip(.8,2.2); a=a*(1+(g-1)*(m*k)[...,None]); print('lid skin',c.round(0))
    return a.clip(0,255).astype('u1')

def lidflat(im,to):   # the same place in the relief and shine pictures: the relief of the old fold drew a pale hair-thin ring on the closed lid
    a=im.astype('f4'); s=im.shape[0]; f=s/2048.; yy,xx=np.mgrid[0:s,0:s].astype('f4')/f
    for x0,x1,yt,yb in W1.LIDS_FLAT:
        q=((xx-(x0+x1)/2)/((x1-x0)/2+14))**2+((yy-W1.LIDS_FLAT_Y)/np.where(yy<W1.LIDS_FLAT_Y,W1.LIDS_FLAT_Y-yt+14,yb-W1.LIDS_FLAT_Y))**2; m=cv2.GaussianBlur((q<1).astype('f4'),(0,0),6*f)[...,None]*.85; a=a*(1-m)+np.array(to,'f4')*m
    return a.clip(0,255).astype('u1')
