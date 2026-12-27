import numpy as np;from PIL import Image
from scipy.ndimage import map_coordinates as mc
def crop(n,yaw,pitch,fov,w,h,out,g):
    a=np.nan_to_num(np.load(f'/tmp/w16/a/{n}.npy').astype('f4'),posinf=60); H,W=a.shape[:2]; f=.5*w/np.tan(np.radians(fov/2)); x,y=np.meshgrid(np.arange(w)-w/2+.5,np.arange(h)-h/2+.5); z=np.full_like(x,f); p=np.radians(pitch); y2=y*np.cos(p)-z*np.sin(p); z2=y*np.sin(p)+z*np.cos(p); lon=np.arctan2(x,z2)+np.radians(yaw); lat=np.arctan2(y2,np.hypot(x,z2))
    u=((lon/(2*np.pi)+.5)%1)*W-.5; v=(lat/np.pi+.5)*H-.5; o=np.stack([mc(a[...,c],[v,u],order=1,mode='wrap') for c in range(3)],-1); o/=np.percentile(o,90); m=o.mean(-1,keepdims=True); o=m+(o-m)*.72; Image.fromarray((np.clip(o*g,0,1)**(1/2.2)*255).astype('u1')).save(out)
crop('warm_restaurant_night',-30,2,78,900,640,'/tmp/w16/in0.png',.8); crop('warm_restaurant_night',-150,2,80,900,640,'/tmp/w16/in1.png',.8); crop('warm_restaurant_night',100,2,75,900,640,'/tmp/w16/in2.png',.8); crop('warm_bar',-95,3,80,900,640,'/tmp/w16/in3.png',.8)
