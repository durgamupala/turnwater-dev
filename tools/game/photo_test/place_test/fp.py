import json,subprocess,sys,numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates as mc
Image.MAX_IMAGE_PIXELS=None
def g(u,o=None): return subprocess.run(['curl','-s','-m','90','-A','asset-fetch-client/1.0',u]+(['-o',o] if o else []),capture_output=True).stdout
def view(f,yaw,pitch,fov,W=786,H=1478):
    a=np.asarray(Image.open(f).convert('RGB')); h,w=a.shape[:2]; t=np.tan(np.radians(fov/2)); y,x=np.mgrid[0:H,0:W]; X=(x+.5-W/2)/(H/2)*t; Y=-(y+.5-H/2)/(H/2)*t; Z=np.ones_like(X); p=np.radians(pitch); Y,Z=Y*np.cos(p)+Z*np.sin(p),Z*np.cos(p)-Y*np.sin(p); lon=np.arctan2(X,Z)+np.radians(yaw); lat=np.arctan2(Y,np.hypot(X,Z)); u=(lon/(2*np.pi)+.5)%1*w-.5; v=(.5-lat/np.pi)*h-.5
    return Image.fromarray(np.stack([mc(a[...,c],[v,u],order=1,mode='wrap') for c in range(3)],-1).astype('u1'))
if __name__=='__main__':
    n=sys.argv[1]; f=f'/tmp/w14/ref/{n}.jpg'; import os
    if not os.path.exists(f): d=json.loads(g('https://api.polyhaven.com/files/'+n)); g(d['tonemapped']['url'],f)
    a=Image.open(f); print(n,a.size); c=Image.new('RGB',(8*200,376))
    for k in range(8): c.paste(view(f,k*45,-4,62,200,376),(k*200,0))
    c.save(f'/tmp/w14/ref/s_{n}.png')
