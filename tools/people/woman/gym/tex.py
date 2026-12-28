# tex.py : knitted cloth, made as threads: a tile of loops with its light and its colour
import cv2,numpy as np
def tile(name,wales,courses,rgb,mottle,hair,depth,n=1024,seed=1,rib=0):
    r=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n]/n; u=x*wales; v=y*courses; fu=u%1; col=np.abs(fu-.5)*2
    # each loop is a V: two legs that lean to the middle
    ph=(v+ (1-np.abs(fu*2-1))*.75)%1; h=(np.sin(np.pi*np.clip(np.where(fu<.5,fu,1-fu)*2,0,1))**.7)*(.55+.45*np.sin(np.pi*ph)**1.2)
    def noise(s,k): a=r.standard_normal((n,n)).astype('f4'); f=np.fft.fft2(a); fx=np.fft.fftfreq(n)*n; F=np.exp(-(fx[:,None]**2/(2*k[1]**2)+fx[None]**2/(2*k[0]**2))); q=np.real(np.fft.ifft2(f*F)); return q/q.std()*s
    h=h+noise(.10,(140,140))+noise(.06,(20,20))+hair*noise(.12,(300,60))
    if rib: h=h*.35+1.6*np.sin(np.pi*(x*rib%1))**1.1
    gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0); N=np.dstack([-gx*depth,gy*depth,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2,keepdims=True); im=((N*.5+.5)*255).clip(0,255).astype('u1')
    th=noise(1,(wales*1.2,14)); c=np.ones((n,n,3))*np.array(rgb,float); c*=(1+mottle*np.clip(th,-1.6,1.6)*.5+.05*noise(1,(6,6)).clip(-2,2)*.4)[...,None]; hh=(h-h.min())/np.ptp(h); c*=(.80+.26*np.clip(hh*1.3,0,1))[...,None]
    cv2.imwrite(f'gym/{name}_col.png',c.clip(0,255).astype('u1')[...,::-1]); cv2.imwrite(f'gym/{name}_nrm.png',im[...,::-1])
if __name__=='__main__':
    tile('sweat',64,80,(104,108,115),.15,1.,5.5); tile('sweatrib',40,80,(99,103,110),.13,.6,7,rib=20,seed=2)
    tile('top',80,96,(58,84,112),.12,.4,4.5,seed=3); tile('toprib',40,80,(54,79,106),.10,.4,7,rib=24,seed=4)

    tile('shoe',96,96,(66,72,84),.06,.3,3.5,seed=5)
    tile('jump',56,68,(66,78,56),.22,.9,5.5,seed=6); tile('jumprib',40,80,(62,73,52),.20,.7,7,rib=20,seed=7); tile('wool',110,110,(50,51,55),.30,1.1,3.0,seed=8)
