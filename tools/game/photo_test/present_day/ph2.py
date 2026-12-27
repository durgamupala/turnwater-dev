import urllib.request,json,io,numpy as np
from PIL import Image; from scipy.ndimage import map_coordinates as mc
Image.MAX_IMAGE_PIXELS=None
UA={'User-Agent':'asset-fetch-client/1.0'}
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=90).read()
N=('konigsallee','cobblestone_street_night','viale_giuseppe_garibaldi','hansaplatz','rathaus'); o=Image.new('RGB',(1600,5*376))
for r,n in enumerate(N):
    f=json.loads(g('https://api.polyhaven.com/files/'+n)); im=Image.open(io.BytesIO(g(f['tonemapped']['url']))).convert('RGB'); print(n,im.size)
    if im.width>12000: im=im.resize((12000,6000),Image.LANCZOS)
    a=np.asarray(im); H,W=a.shape[:2]
    for k in range(8):
        w,h=786,1478; F=.5*h/np.tan(np.radians(31)); x,y=np.meshgrid(np.arange(w)-w/2+.5,np.arange(h)-h/2+.5); z=np.full_like(x,F); lon=np.arctan2(x,z)+np.radians(45*k); lat=np.arctan2(y,np.hypot(x,z)); u=((lon/(2*np.pi)+.5)%1)*W-.5; v=(lat/np.pi+.5)*H-.5
        q=Image.fromarray(np.stack([mc(a[...,c],[v,u],order=1,mode='wrap') for c in range(3)],-1)); q.save(f'ph/{n}_{k}.png',compress_level=1); o.paste(q.resize((200,376)),(200*k,376*r))
o.save('/tmp/w16/ph.jpg')
