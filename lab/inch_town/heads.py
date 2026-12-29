# Heads for the twenty-eight soldiers: Adam's (26) and Victor's (58), which have one picture layout, become one light head that goes from the one to the other. 1. heads_dump.cjs 2. this 3. heads.mjs
#   python heads.py SRC young.fig OUTDIR
import json,base64,sys,numpy as np,cv2
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
from scipy.spatial import cKDTree
SRC,YOUNG,OUT=sys.argv[1:4]; d=lambda s,t='f4':np.frombuffer(base64.b64decode(s),t).copy()
DY,DZ,CROP=.085,.012,.75
def load(f):
    J=json.load(open(f'{SRC}/{f}.json')); return {m['name'].split('_',1)[1]:m for m in J['m']}
A,V=load('adam'),load('victor'); M={}
for n,X in (('a',A),('v',V)):
    m=X['head']; M[n]={k:d(m[k]).reshape(-1,2 if k=='U' else 3) for k in 'PNU'}; M[n]['mo']={k:d(v).reshape(-1,3) for k,v in m['mo'].items()}; M[n]['I']=d(m['I'],'u4').reshape(-1,3)
# ---- pictures
W,H=1024,768; gy,gx=np.mgrid[0:H//2,0:W//2]; GU=np.stack([(gx+.5)/(W//2),(gy+.5)/(H//2)*CROP],-1)
def lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
blur=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
TARGET=np.array([.345,.172,.104]); cols=[];nors=[]
for n,f in (('a','adam'),('v','victor')):
    U,P=M[n]['U'],M[n]['P']; pos=np.stack([LinearNDInterpolator(U,P[:,k])(GU) for k in range(3)],-1); near=np.stack([NearestNDInterpolator(U,P[:,k])(GU) for k in range(3)],-1); pos=np.where(np.isnan(pos),near,pos); pos=cv2.resize(pos.astype('f4'),(W,H)); x,y,z=np.abs(pos[...,0]),pos[...,1],pos[...,2]
    im=cv2.imread(f'{SRC}/{f}_head_col.png')[...,:3][...,::-1]; im=cv2.resize(im[:int(2048*CROP)],(W,H),interpolation=cv2.INTER_AREA)/255.; L=im@[.3,.59,.11]; Lb=blur(L,1.2); ch=(im[...,0]-im[...,2])/(im[...,0]+.02); chb=blur(ch,2.5)
    ear=(x>.078)&(y<1.63)&(y>1.545)&(z<.06)&(chb>.2)
    dark=np.maximum(ss(.36,.24,Lb),ss(.26,.16,chb)); scalp=ss(1.6,1.63,y)*1.0; side=(z<.075); hair=dark*np.where((y>1.636)|(side&(y>1.535)),1,0); brow=ss(.50,.36,Lb)*((y>1.6085)&(y<1.632)&(x<.062)&(z>.06)); hair=np.where(ear,0,hair)
    print(f,'hair part',hair.mean(),'brow',brow.mean())
    m=np.clip(np.maximum(hair,brow),0,1); C=lin(im)
    lips=ss(.029,.024,x)*ss(.0135,.0105,np.abs(y-1.531))*(z>.09)
    ref=(z>.07)&(y>1.568)&(y<1.592)&(m<.02)&(x>.03); mean=np.median(C[ref],0); print('cheek',mean)
    good=(1-ss(.0,.12,cv2.dilate(m,np.ones((17,17)))))+1e-4
    beard=ss(1.572,1.556,y)*(1-lips)*(z>-.02)*ss(1.44,1.47,y); good2=good*(1-beard)
    g3=np.clip(good2-2e-2,0,1)*(z>-.03)*(y>1.5); low=np.stack([(blur(C[...,k]*g3,30)+.08*blur(C[...,k]*g3,90)+2e-3*mean[k])/(blur(g3,30)+.08*blur(g3,90)+2e-3) for k in range(3)],-1); own=np.stack([blur(C[...,k]*good,9)/blur(good,9) for k in range(3)],-1); hi=np.clip(C/np.maximum(own,1e-3),.6,1.5)
    # the beard's grey goes, its pores stay; under the hair there is skin
    k=(beard*.97)[...,None]; C=C*(1-k)+(low*(1+(hi-1)*.35))*k; k=blur(ss(.02,.3,cv2.dilate(m,np.ones((13,13)))),2.5)[...,None]; C=C*(1-k)+low*k
    far=np.stack([blur(C[...,q],110) for q in range(3)],-1); C=C*(mean/far)**(.55 if n=='a' else .45); C=C/mean*TARGET; k=ss(1.512,1.494,y)[...,None]; C=C*(1-k)+TARGET*.95*k; k=(ss(.09,.10,x)*0+ss(.36,.2,srgb(C)@[.3,.59,.11])*(x>.055))[...,None]; C=C*(1-k)+TARGET*.85*k
    # hair: how thick, and light and dark of the strands
    st=np.clip(L/np.maximum(blur(L,7),.02),.5,1.6); a=np.clip(m,0,1)*np.clip(.72+.45*(st-1),.45,1)
    a=np.clip(a,0,1); cols.append(np.dstack([srgb(C),a])); cv2.imwrite(f'{OUT}/look_{f}.png',(np.dstack([srgb(C)[...,::-1]*(1-a[...,None]*.9)])*255).astype('uint8'))
    q=cv2.imread(f'{SRC}/{f}_head_nor.png')[...,:3][...,::-1]; w=q.shape[0]; q=q[:int(w*CROP)]/255.*2-1; q=cv2.resize(q,(W//2,H//2),interpolation=cv2.INTER_AREA)
    G=srgb(C)@[.3,.59,.11]; h=blur(G,1.0)-blur(G,9); h=cv2.resize(h*(1-ss(.0,.1,cv2.dilate(m,np.ones((25,25)))))*(1-lips),(W//2,H//2),interpolation=cv2.INTER_AREA); amp=2.6 if n=='v' else .9; q[...,0]-=cv2.Sobel(h,cv2.CV_64F,1,0,ksize=3)*amp*.5; q[...,1]+=cv2.Sobel(h,cv2.CV_64F,0,1,ksize=3)*amp*.5; q/=np.linalg.norm(q,axis=2,keepdims=True)+1e-6; nors.append(q*.5+.5)
    M[n]['hair']=m
col=(np.hstack(cols)*255+.5).astype('uint8'); cv2.imwrite(f'{OUT}/heads_col.png',col[...,[2,1,0,3]]); cv2.imwrite(f'{OUT}/heads_nor.png',(np.hstack(nors)*255+.5).astype('uint8')[...,::-1])
# ---- shape: Adam's, and what makes Victor of it
a,v=M['a'],M['v']; keep=a['P'][:,1]>1.443; tri=a['I'][keep[a['I']].all(1)]
def carry(X):
    o=np.stack([LinearNDInterpolator(v['U'],X[:,k])(a['U']) for k in range(3)],-1); near=np.stack([NearestNDInterpolator(v['U'],X[:,k])(a['U']) for k in range(3)],-1); return np.where(np.isnan(o),near,o)
old=carry(v['P'])-a['P']; old=np.where(np.linalg.norm(old,axis=1,keepdims=True)>.03,0,old); print('to Victor: most',np.linalg.norm(old,axis=1).max(),'mean',np.linalg.norm(old,axis=1).mean()); oldn=carry(v['N'])
def at(m,U): px=np.clip((U[:,0]*W).astype(int),0,W-1); py=np.clip((U[:,1]/CROP*H).astype(int),0,H-1); return np.where(U[:,1]<CROP,m[py,px],0)
hs=np.maximum(at(a['hair'],a['U']),at(v['hair'],a['U']))*(a['P'][:,1]>1.53)
e=A['eyes']; eP,eN,eU,eI=d(e['P']).reshape(-1,3),d(e['N']).reshape(-1,3),d(e['U']).reshape(-1,2),d(e['I'],'u4').reshape(-1,3)
# bones and weights from the young body's own neck
b=open(YOUNG,'rb').read(); l=int.from_bytes(b[:4],'little'); h=json.loads(b[4:4+l]); K={'Uint16':'u2','Float32':'f4','Int8':'i1','Uint8':'u1','Int16':'i2'}; arr={q[0]:np.frombuffer(b,K[q[1]],q[3],4+l+q[2]) for q in h['arrays']}; yP=arr['position'].reshape(-1,3); yJ=arr['skinIndex'].reshape(-1,4); yK=arr['skinWeight'].reshape(-1,4); names=[q['n'] for q in h['bones']]; ok=np.isin(np.array(names)[yJ[:,0]],['Head','neck_01','spine_03'])&(np.hypot(yP[:,0],yP[:,2])<.17)&(yP[:,1]>1.5)&(arr['part']==0)
hb,nb,sb=[names.index(q) for q in('Head','neck_01','spine_03')]; wt=np.zeros((ok.sum(),3)); 
for k in range(4):
    for i,bn in enumerate((hb,nb,sb)): wt[:,i]+=np.where(yJ[ok][:,k]==bn,yK[ok][:,k],0)/255.
wt/=np.maximum(wt.sum(1,keepdims=True),1e-6)
def weigh(P): D,I=cKDTree(yP[ok]).query(P,k=6); q=1/(D+.002); q/=q.sum(1,keepdims=True); return (wt[I]*q[...,None]).sum(1)
sh=np.array([0,DY,DZ]); hP=a['P']+sh; w=weigh(hP); w[hP[:,1]>1.63]=[1,0,0]
S=dict(P=hP,N=a['N'],U=a['U']/[1,CROP],old=old,oldn=oldn,W=w,hair=hs,blink=a['mo']['blink_L']+a['mo']['blink_R'],open=a['mo']['mouth_open'],smile=a['mo']['smile'],I=tri,eP=eP+sh,eN=eN,eU=eU,eI=eI)
json.dump({k:[str(np.asarray(x).dtype),list(np.asarray(x).shape),base64.b64encode((np.asarray(x).astype('u4') if k in('I','eI') else np.asarray(x).astype('f4')).tobytes()).decode()] for k,x in S.items()}|{'bones':[hb,nb,sb]},open(f'{OUT}/heads.json','w')); print('triangles',len(tri),'hair corners',(hs>.3).sum())
