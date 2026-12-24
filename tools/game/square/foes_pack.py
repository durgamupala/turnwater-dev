# foes_sheet.py's pictures -> foe_a.ktx2, foe_b.ktx2 (every pose, 16 x 18 cells of 160 x 192) and foe_near.ktx2 (the poses you meet close by, 8 x 8 cells of 320 x 384). python3 foes_pack.py <folder> <out folder>. Colour: sqrt(c / 3), not multiplied with alpha
import sys,os,json,subprocess,numpy as np,OpenEXR
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
SRC,OUT=sys.argv[1:3];TK='/tmp/lab/out/proof/dl_ktx/x/bin/toktx';C=json.load(open(OUT+'/foe.json'))['clips']
def cell(a):
    n,f,q=a;P={k:c.pixels for p in OpenEXR.File(f'{SRC}/{n}{f:03d}.exr').parts for k,c in p.channels.items()};c=np.asarray(P['RGBA'] if 'RGBA' in P else np.dstack([P[k] for k in 'RGBA']),'f4')
    if q>1: h,w=c.shape[:2];c=c.reshape(h//q,q,w//q,q,4).mean((1,3))
    a=c[...,3:];rgb=np.where(a>.01,c[...,:3]/np.maximum(a,.01),0)
    for _ in range(4): # the colour runs on past the edge: no dark rim
        m=(a>.01)|(rgb.sum(-1,keepdims=True)>0);s=sum(np.roll(np.where(m,rgb,0),d,x) for x in (0,1) for d in (-1,1));k=sum(np.roll(m*1.,d,x) for x in (0,1) for d in (-1,1));rgb=np.where(m,rgb,s/np.maximum(k,1))
    a[[0,-1]]=0;a[:,[0,-1]]=0;return (np.clip(np.dstack([np.sqrt(np.clip(rgb/3,0,1)),a]),0,1)*255+.5).astype('u1')
def sheet(name,L,cols,rows,q):
    with ProcessPoolExecutor(4) as ex: c=list(ex.map(cell,[(n,f,q) for n,f in L],chunksize=16))
    c+=[c[0]*0]*(cols*rows-len(c));s=np.vstack([np.hstack(c[i*cols:(i+1)*cols]) for i in range(rows)]);p=f'/tmp/{name}.png';Image.fromarray(s,'RGBA').save(p,compress_level=1)
    subprocess.run([TK,'--t2','--genmipmap','--encode','uastc','--uastc_quality','1','--uastc_rdo_l','2.5','--uastc_rdo_d','8192','--zcmp','18','--assign_oetf','linear','--assign_primaries','none',f'{OUT}/{name}.ktx2',p],check=True);print(name,s.shape,os.path.getsize(f'{OUT}/{name}.ktx2')//1024,'KB')
NEAR=['Get_Up','Dash','Fire','Advance_Ready','Blown'];near=[C[c][0]+i for c in NEAR for i in range(C[c][1])]
if __name__=='__main__':
    sheet('foe_a',[('a',f) for f in range(270)],16,18,2);sheet('foe_b',[('b',f) for f in range(270)],16,18,2);sheet('foe_near',[('b',f) for f in near],8,8,1)
    J=json.load(open(OUT+'/foe.json'));J['near']=near;json.dump(J,open(OUT+'/foe.json','w'))
