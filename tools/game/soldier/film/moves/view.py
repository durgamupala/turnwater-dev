"""quick pictures of rows on the film man: view.py moves.bin out.png 'Clip:t:az,...'"""
import sys,json,struct,numpy as np;from PIL import Image,ImageDraw
PUB='/home/user/turnwater-dev/game/public/next/'
def man(f=PUB+'film_a.bin',lod=0):
    d=open(f,'rb').read();k=struct.unpack('<I',d[:4])[0];L=json.loads(d[4:4+k])[lod];a=4+k;g=lambda t,o,n:np.frombuffer(d,t,n,a+o);v=L['verts'];return g('<u2',L['F'],L['index']).reshape(-1,3),g('<f4',L['P'],v*3).reshape(-1,3).astype(float),g('u1',L['B'],v*4).reshape(-1,4),g('<u2',L['U'],v*2).reshape(-1,2)/65535.
F,P,BN,UV=man();T=np.asarray(Image.open(PUB+'film_a.webp').convert('RGB')).astype(float)/255;t=UV[F].mean(1);COL=T[(t[:,1]*(T.shape[0]-1)).astype(int),(t[:,0]*(T.shape[1]-1)).astype(int)]
kit=BN[:,3];ok=np.isin(kit,[0,1])[F].all(1);F=F[ok];COL=COL[ok];H=np.c_[P,np.ones(len(P))];wt=BN[:,2:3]/255.
def draw(M,az,S=300,el=.12,c=(0,.9,0),wide=2.3):
    Q=np.einsum('vij,vj->vi',M[BN[:,0]],H)*wt+np.einsum('vij,vj->vi',M[BN[:,1]],H)*(1-wt);f=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]);r=np.cross([0,1,0],f);r/=np.linalg.norm(r);u=np.cross(f,r);q=Q-c;x=S/2+q@r*S/wide;y=S/2-q@u*S/wide;z=q@f
    N=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9;s=np.abs(N@f);l=.35+.5*np.clip(N@np.array([.5,.7,.5]),0,1)+.3*s;I=Image.new('RGB',(S*2,S*2),(196,200,204));D=ImageDraw.Draw(I);g=S/2-np.array([[-1,0,-1],[1,0,-1],[1,0,1],[-1,0,1]])@np.c_[r,u]*0
    pts=[((S/2+(np.array(a)-c)@r*S/wide)*2,(S/2-(np.array(a)-c)@u*S/wide)*2) for a in [(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)]];D.polygon(pts,fill=(170,166,158));o=np.argsort(z[F].sum(1));C=(np.clip(COL*1.5*l[:,None],0,1)**.8*255).astype(int);xy=np.stack([x,y],1)*2
    for i in o: D.polygon([tuple(xy[k]) for k in F[i]],fill=tuple(C[i]))
    return I.resize((S,S),Image.LANCZOS)
def big(clips,rows,spec,out):
    o=[]
    for a in spec.split(','):
        k,t,az=a.split(':');c=clips[k];r=int(round(min(float(t)/c['dur'],1)*(c['n']-1)));o.append(draw(rows[c['at']+r],float(az),520,.05,(0,1.35,.35),1.15))
    I=Image.new('RGB',(520*len(o),520));[I.paste(m,(i*520,0)) for i,m in enumerate(o)];I.save(out)
def sheet(clips,rows,spec,out,n=8,S=300):
    T=[];sp=spec.split(',')
    I=Image.new('RGB',(min(n,len(sp))*S,-(-len(sp)//n)*S))
    for i,a in enumerate(sp):
        k,t,az=(a.split(':')+['.7','.7'])[:3];c=clips[k];s=min(float(t)/c['dur'],1)*(c['n']-1);r=int(s);w=s-r;M=rows[c['at']+r]*(1-w)+rows[min(c['at']+r+1,len(rows)-1)]*w if w>0 else rows[c['at']+r]
        m=draw(M,float(az),S);ImageDraw.Draw(m).text((4,4),a,fill=(0,0,0));I.paste(m,(i%n*S,i//n*S))
    I.save(out)
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+n]);return h['clips'],np.frombuffer(b,'<f2',h['rows']*300,4+n+h.get('pose',0)).reshape(-1,25,3,4).astype(float)
if __name__=='__main__': sheet(*load(sys.argv[1]),sys.argv[3],sys.argv[2],int(sys.argv[4]) if len(sys.argv)>4 else 8)
