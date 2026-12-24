# the way up -> one file: python3 hill_pack.py <folder of *.exr + path.json> <out .bin> u|w [quality]. Colour as in trench.webp (root of c/6); see-through where the living field begins
import sys,json,glob,struct,io,math,numpy as np,OpenEXR
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
WS=(780/1688)/(844/390)
def one(a):
    f,k,wide,q=a;P={}
    for p in OpenEXR.File(f).parts:
        for n,c in p.channels.items(): P[n]=c.pixels
    C=[v for n,v in P.items() if 'Combined' in n][0][...,:3].astype('f4');Z=[v for n,v in P.items() if 'Depth' in n][0];Z=(Z[...,0] if Z.ndim==3 else Z).astype('f4');H,W=Z.shape
    T=math.tan(math.radians(k['f'])/2);v=1-(np.arange(H)+.5)/H
    sy=(v*2-1)*T if not wide else ((1-((1-WS)*k['c']+(1-v)*WS))*2-1)*T # height on the tall picture
    pi=math.radians(k['p']);yw=math.radians(k['y']);sx=((np.arange(W)+.5)/W*2-1)*T*780/1688
    fy=math.cos(pi)*math.cos(yw);uy=-math.sin(pi)*math.cos(yw);ry=math.sin(yw);y=k['e'][1]+Z*(fy+sy[:,None]*uy+sx[None]*ry);a_=np.clip((25-y)/5,0,1);a_=a_*a_*(3-2*a_);a_[Z>900]=0
    fr=int(f[-7:-4]);o=np.sqrt(np.clip(C/6,0,1));o=(o*255+.5).astype('u1');b=io.BytesIO()
    if fr<=38: Image.fromarray(o).save(b,'webp',quality=q,method=6)
    else: Image.fromarray(np.dstack([o,(a_*255+.5).astype('u1')]),'RGBA').save(b,'webp',quality=q,method=6,exact=True,alpha_quality=60)
    return b.getvalue()
if __name__=='__main__':
    d,out,m=sys.argv[1:4];q=int(sys.argv[4]) if len(sys.argv)>4 else 62;wide=m=='w';fs=sorted(glob.glob(d+'/*.exr'));P=json.load(open(d+'/path.json'));ids=[int(f[-7:-4]) for f in fs]
    with ProcessPoolExecutor(3) as ex: B=list(ex.map(one,[(f,P[i],wide,q+(12 if i>95 or i<44 else 0)) for f,i in zip(fs,ids)]))
    path=[[round(v,4) for v in (P[i]['e'][0],P[i]['e'][2],-P[i]['e'][1],P[i]['y'],P[i]['p'],P[i]['f'],(P[i]['c']-.62)*(1-WS) if wide else 0)] for i in ids]
    h=json.dumps(dict(fps=24*len(fs)/104 if len(fs)<104 else 24,box=[0,round((1-WS)*.62,6),1,round(WS,6)] if wide else [0,0,1,1],path=path,len=[len(b) for b in B]),separators=(',',':')).encode();open(out,'wb').write(struct.pack('<I',len(h))+h+b''.join(B));print(len(fs),'pictures',sum(map(len,B))//1024,'KB')
