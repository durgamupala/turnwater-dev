# lids.py : upper eyelids in her own skin: colour from round about, pores from the forehead, a crease above and the shade of the lashes below
import cv2,numpy as np
a=cv2.imread('h_col_v15.png').astype('f4'); s=a.shape[0]; h=np.load('h_uv.npz'); d=dict(np.load('ex.npz')); K=[np.abs(d[f'body|key|eye-{x}-closure']).sum(1) for x in('left','right')]; fm=d['body|Q'][h['fm']]; out=a.copy()
low=cv2.GaussianBlur(a,(0,0),9); fine=a-low; rng=np.random.default_rng(3)
for k in K:
    f=(k[fm]>k.max()*.02).any(1); m=np.zeros((s,s),'u1')
    for q in h['O'][f]: cv2.fillPoly(m,[np.int32(np.round(q*s))],255)
    c=a[int(np.median(np.where(m)[0])),int(np.median(np.where(m)[1]))]; flat=(np.linalg.norm(a-c,axis=2)<42)&(cv2.dilate(m,np.ones((9,9)))>0); m=(flat*255).astype('u1'); n,lb,st,_=cv2.connectedComponentsWithStats(m); m=((lb==1+st[1:,4].argmax())*255).astype('u1'); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9))); m=((cv2.GaussianBlur(m,(0,0),6)>127)*255).astype('u1'); g=cv2.dilate(m,cv2.getStructuringElement(2,(13,13)))
    y,x=np.where(g); y0,y1,x0,x1=y.min()-40,y.max()+40,x.min()-30,x.max()+30; box=np.s_[y0:y1,x0:x1]
    # skin from above and beside only: below is the ball's edge
    g2=g.copy(); ym=np.where(m)[0].max(); g2[ym-6:y1,x0:x1]=255; base=cv2.inpaint(np.clip(cv2.GaussianBlur(a,(0,0),2)[box],0,255).astype('u1'),g2[box],9,cv2.INPAINT_TELEA).astype('f4'); base=cv2.GaussianBlur(base,(0,0),9)
    fy=int(y0-190); por=fine[fy:fy+(y1-y0),x0:x1]; por=np.where(np.abs(por).max(2,keepdims=True)>26,0,por)
    M=m[box]>0; up=cv2.distanceTransform((np.cumsum(M,0)>0).astype('u1'),cv2.DIST_L2,5); dn=cv2.distanceTransform((np.cumsum(M[::-1],0)[::-1]>0).astype('u1'),cv2.DIST_L2,5)
    t=base*np.array([.88,.87,.92],'f4')+por*.8; X_=np.arange(M.shape[1]); xm=np.where(M.any(0))[0]; side=np.clip((X_-xm.min()-8)/25,0,1)*np.clip((xm.max()-8-X_)/25,0,1); t*=(1-.20*np.exp(-((up-5)/3.5)**2))[...,None]; t*=(1-.42*np.exp(-(dn/5.)**2)*side)[...,None]
    w=cv2.GaussianBlur((cv2.dilate(m,np.ones((5,5)))[box]/255.).astype('f4'),(0,0),2.5)[...,None]; out[box]=out[box]*(1-w)+t*w; print('lid',M.sum(),c)
# lower lids: the flat patch under the lashes gets the skin of the cheek below it, or its edge is a ring when she squints
for px in(746,1317):
    py=842; q=out[py-90:py+130,px-150:px+150]; c=np.median(out[py-8:py+8,px-8:px+8].reshape(-1,3),0); f=((np.linalg.norm(cv2.GaussianBlur(q,(0,0),1.5)-c,axis=2)<16)*255).astype('u1'); f=cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((7,7))); n,lb,st,_=cv2.connectedComponentsWithStats(f); m=((lb==lb[90,150])*255).astype('u1'); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25))); m=cv2.dilate(m,np.ones((13,13))); print('lower lid patch',(m>0).sum(),c)
    hole=m.copy(); top=np.where(m.any(1))[0].min(); hole[:top+14]=255   # nothing of the lash line runs in
    base=cv2.GaussianBlur(cv2.inpaint(np.clip(cv2.GaussianBlur(q,(0,0),3),0,255).astype('u1'),hole,15,cv2.INPAINT_TELEA).astype('f4'),(0,0),8); po=fine[py+60:py+280,px-150:px+150]; po=np.where(np.abs(po).max(2,keepdims=True)>26,0,po); y=np.arange(q.shape[0])[:,None,None]; t=base*(1-.10*np.exp(-np.clip(y-top,0,None)/22.))+po*.8
    w=cv2.GaussianBlur((m/255.).astype('f4'),(0,0),5)[...,None]; w[:top+3]=0; x_=np.abs(np.arange(300)-150.); w=w*np.clip((104-x_)/34,0,1)[None,:,None]; out[py-90:py+130,px-150:px+150]=q*(1-w)+t*w
# a nick in the middle of the upper lip, left from the photograph
m=np.zeros((s,s),'u1'); cv2.ellipse(m,(1028,1232),(16,14),0,0,360,255,-1); m[1240:]=0; o8=np.clip(out,0,255).astype('u1'); f_=cv2.inpaint(o8,m,7,cv2.INPAINT_TELEA); out=f_.astype('f4')
cv2.imwrite('h_col.png',np.clip(out,0,255).astype('u1')); b=out[600:830,600:1451]; cv2.imwrite('/tmp/vw/hc.jpg',cv2.resize(b,None,fx=1.6,fy=1.6))
