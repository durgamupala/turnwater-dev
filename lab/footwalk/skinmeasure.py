from PIL import Image, ImageCms; import numpy as np,sys
def lab(rgb):
    c=np.asarray(rgb,float)/255; c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92); X=c@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/np.array([.9505,1,1.089]); f=np.where(X>.008856,np.cbrt(X),7.787*X+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def m(n,f,pts,r):
    a=np.asarray(Image.open(f).convert('RGB')); o=[]
    for x,y in pts: L=np.median(lab(a[y-r:y+r,x-r:x+r]).reshape(-1,3),0); o.append('L%.0f a%.1f b%.1f h%.0f C%.0f'%(*L,np.degrees(np.arctan2(L[2],L[1])),np.hypot(L[1],L[2])))
    print(n.ljust(14),' | '.join(o))
R='ffhq.png'
m('photo man',R,[(817,82),(866,85),(845,30)],5); m('photo woman',R,[(180,300),(355,300),(240,200)],12); m('photo baby',R,[(612,170),(700,150),(640,60)],10); m('photo senior',R,[(915,414),(942,414),(928,396)],3); m('photo boy cap',R,[(916,232),(943,232)],3); m('photo youngman',R,[(918,42),(940,42)],3); m('photo oldlady',R,[(922,292),(946,292)],3); m('photo hat man',R,[(918,482),(935,482)],3)
D=sys.argv[1] if len(sys.argv)>1 else '../st/faces1/'
for n,p in dict(hero_sun=[(189,445),(320,420),(230,340)],hero_shade=[(196,452),(310,430)],hero_kitchen=[(202,445),(310,430),(230,340)],hero_bakery=[(202,445),(310,430)],bram_bakery=[(202,405),(310,400)],old_sun=[(196,379),(351,393),(260,290)],pia_sun=[(202,427),(310,430)]).items(): m(n,D+n+'.jpg',p,9)
