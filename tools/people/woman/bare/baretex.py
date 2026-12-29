# baretex.py : white ribbed cotton and blue denim as threads, one tile each -> gym/rib_*.png gym/bind_*.png gym/denim_*.png
import cv2,numpy as np
n=1024; y,x=np.mgrid[0:n,0:n]/n; r=np.random.default_rng(4)
def noise(k): a=r.standard_normal((n,n)); f=np.fft.fft2(a); q=np.fft.fftfreq(n)*n; q=np.real(np.fft.ifft2(f*np.exp(-(q[:,None]**2/(2*k[1]**2)+q[None]**2/(2*k[0]**2))))); return q/q.std()
def save(name,h,depth,c):
    gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0); N=np.dstack([-gx*depth,gy*depth,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2,keepdims=True); cv2.imwrite(f'gym/{name}_nrm.png',((N*.5+.5)*255).clip(0,255).astype('u1')[...,::-1]); cv2.imwrite(f'gym/{name}_col.png',c.clip(0,255).astype('u1')[...,::-1])
def loops(w,c): u=(x*w)%1; v=(y*c+(1-np.abs(u*2-1))*.6)%1; return np.sin(np.pi*u)**.6*(.5+.5*np.sin(np.pi*v))
for name,ribs in(('rib',32),('bind',44)):   # a tile is 11.5 cm: a rib of 3.6 mm, two threads up and one valley
    p=(x*ribs)%1; R_=np.clip(np.sin(np.pi*p)*1.5,0,1)**.8; h=R_*1.6+loops(ribs*3,150)*.35*R_+.06*noise((160,160)); c=np.array([222,219,212.])*(1-.17*(1-R_)**1.5+.012*noise((60,60))+.008*noise((4,4)))[...,None]; save(name,h,3.2,c)
# denim: warp dyed, weft white, three over one, the line leaning up to the right; the dye is worn off the high threads
W=150; u=x*W; v=y*W; d=((u-v)/3)%1; tw=np.clip(np.sin(np.pi*d)*1.35,0,1); slub=noise((70,6)); slub2=noise((220,14)); wf=noise((8,110)); h=tw+.25*np.abs(np.sin(np.pi*u))+.12*slub2; bl=np.array([92,121,158.]); wh=np.array([196,205,214.]); a=np.clip(.30*(1-tw)+.12+.018*slub+.015*wf+.08*slub2*.5+.08*noise((300,300)),0,.9)[...,None]; save('denim',h,1.7,(bl*(1-a*.8)+wh*a*.8)*(.93+.09*tw)[...,None]*(1+.010*noise((6,5))+.012*noise((25,8)))[...,None])
