# lays each evening's page into the lamplit notebook. Out: night_close.webp (the whole notebook, right page empty) and page_<n>.webp (only the right page, as it stands in the picture)
import sys;sys.path.insert(0,'/tmp/lab/kitchen')
from pack import *
if __name__=='__main__':
    C=rd(B+'nbook_000.exr')[0];U=rd(B+'pageuv_000.exr')[0];H,W=C.shape[:2];m=np.clip(U[...,2],0,1);uv=U[...,:2]/np.maximum(m,.01)[...,None]
    ys,xs=np.where(m>.5);x0,x1,y0,y1=xs.min()-6,min(W,xs.max()+7),ys.min()-6,min(H,ys.max()+7);print('rect',W,H,x0/W*.46+.38,x1/W*.46+.38,y0/H*.42+.58,y1/H*.42+.58,'uv',uv[m>.99].min(0),uv[m>.99].max(0))
    g=lambda c:webp(grade(c,exp=1.9,win=(.38,.84,.58,1)),80,1000);open(O+'/night_close.webp','wb').write(g(C))
    for n in ('n1','n2','n3','n3b','n4','n5','n6','n7','n8'):
        T=(np.asarray(Image.open(f'nights/{n}.png').convert('RGB'),'f4')/255)**2.2;h,w=T.shape[:2];S=np.stack([ndi.map_coordinates(ndi.gaussian_filter(T[...,c],1.2),[(1-uv[...,1])*h,uv[...,0]*w],order=1,mode='nearest') for c in range(3)],-1);D=C*(1-m[...,None]+S*m[...,None])
        o=grade(D,exp=1.9,win=(.38,.84,.58,1))[y0:y1,x0:x1];i=img(o);k=1000/W;i=i.resize((round(i.width*k),round(i.height*k)),Image.LANCZOS);i.save(f'{O}/page_{n[1:]}.webp',quality=80,method=5);print(n,i.size,os.path.getsize(f'{O}/page_{n[1:]}.webp'))
