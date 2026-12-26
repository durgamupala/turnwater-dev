from PIL import Image, ImageFilter; import numpy as np
from scipy import ndimage as nd
O='/tmp/ptb/game/public/foot/leaf/'
def cut(f,th=46):
    a=np.asarray(Image.open(f).convert('RGB')).astype(np.float32); m=np.asarray(Image.open(f).convert('RGB').filter(ImageFilter.GaussianBlur(1.2))).max(2)>th
    m=nd.binary_opening(m,iterations=1); l,n=nd.label(m); s=nd.sum(m,l,range(1,n+1)); m=np.isin(l,[i+1 for i,v in enumerate(s) if v>1500])
    h,k=nd.label(~m); s=nd.sum(~m,h,range(1,k+1)); m|=np.isin(h,[i+1 for i,v in enumerate(s) if v<260])
    m=nd.binary_erosion(m,iterations=1); al=np.clip(nd.gaussian_filter(m.astype(np.float32),1.0)*1.2-.1,0,1)
    # colour runs on past the rim, so that no black creeps in
    i=nd.distance_transform_edt(~m,return_distances=False,return_indices=True); return a[i[0],i[1]],al,m
def fin(rgb,al,target):
    w=al>.5; g=target/(rgb[w]@np.array([.3,.6,.1])).mean(); r=np.clip(rgb*g,0,255); return np.dstack([r,al*255]).astype('uint8')
c,al,m=cut('cb0.png',40); y,x=np.where(m); b=(x.min()-6,y.min()-6,x.max()+6,y.max()+4); im=Image.fromarray(fin(c,al,162),'RGBA').crop(b).resize((512,512),Image.LANCZOS); im.save(O+'cabbage.webp',quality=88)
c,al,m=cut('iv0.png',44); im=Image.fromarray(fin(c,al,150),'RGBA').crop((310,0,750,950)).resize((270,512),Image.LANCZOS); o=Image.new('RGBA',(512,512),(104,125,84,0))
o.alpha_composite(im.transpose(Image.FLIP_LEFT_RIGHT).resize((262,440),Image.LANCZOS),(250,0)); o.alpha_composite(im,(0,0)); o.save(O+'ivy.webp',quality=88)
c,al,m=cut('bn0.png',52); y,x=np.where(m); im=Image.fromarray(fin(c,al,150),'RGBA').crop((x.min()-6,y.min()-6,x.max()+6,1024)).resize((400,512),Image.LANCZOS); o=Image.new('RGBA',(512,512),(110,135,80,0)); o.alpha_composite(im,(56,0)); o.save(O+'bean.webp',quality=88)
s=Image.new('RGB',(1536,512),(150,60,60))
for i,n in enumerate(['cabbage','ivy','bean']): q=Image.open(O+n+'.webp'); s.paste(q,(i*512,0),q)
s.save('lf.jpg')
