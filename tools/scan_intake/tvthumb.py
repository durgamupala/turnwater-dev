# Read single thumbnails out of TexVerse's 105 GB split zip by HTTP range (no full download).
import struct,subprocess,sys,json,os,time,zlib
B='https://huggingface.co/datasets/YiboZhang2001/TexVerse/resolve/main/thumbnails/thumbnails_part_%02d'
S=[34888495032,34888495032,34888495033]; T=sum(S)
SIG={}
def signed(p,fresh=False):   # one signed CDN link per part, reused (one hub call instead of one per picture)
    if fresh or p not in SIG:
        for k in range(12):
            u=subprocess.run(['curl','-s','-o','/dev/null','-w','%{redirect_url}',B%p],capture_output=True,text=True).stdout
            if u: SIG[p]=u; break
            time.sleep(15)
    return SIG[p]
def rng(a,n):
    out=b''
    while n>0:
        p=0; o=a
        while o>=S[p]: o-=S[p]; p+=1
        m=min(n,S[p]-o)
        for k in range(8):
            r=subprocess.run(['curl','-s','-m','170','-r',f'{o}-{o+m-1}',signed(p,k>1)],capture_output=True).stdout
            if len(r)==m: break
            time.sleep(2)
        else: raise IOError('range')
        out+=r; a+=m; n-=m
    return out
def index(path):
    tail=rng(T-70000,70000); i=tail.rfind(b'PK\x06\x07')
    off=struct.unpack('<Q',tail[i+8:i+16])[0]; e=rng(off,56); assert e[:4]==b'PK\x06\x06'
    cnt,size,start=struct.unpack('<QQQ',e[32:56]); print('entries',cnt,'cd bytes',size)
    parts=[]; 
    for a in range(0,size,16<<20): parts.append(rng(start+a,min(16<<20,size-a)))
    cd=b''.join(parts); p=0; f=open(path,'w')
    while p<len(cd) and cd[p:p+4]==b'PK\x01\x02':
        meth,=struct.unpack('<H',cd[p+10:p+12]); cs,us,nl,xl,cl=struct.unpack('<IIHHH',cd[p+20:p+34]); lo,=struct.unpack('<I',cd[p+42:p+46])
        nm=cd[p+46:p+46+nl].decode('utf8','replace'); x=cd[p+46+nl:p+46+nl+xl]; q=0
        while q+4<=len(x):
            h,l=struct.unpack('<HH',x[q:q+4]); 
            if h==1:
                v=x[q+4:q+4+l]; j=0
                if us==0xffffffff: us,=struct.unpack('<Q',v[j:j+8]); j+=8
                if cs==0xffffffff: cs,=struct.unpack('<Q',v[j:j+8]); j+=8
                if lo==0xffffffff: lo,=struct.unpack('<Q',v[j:j+8])
            q+=4+l
        if cs: f.write(f'{nm}\t{lo}\t{cs}\t{meth}\n')
        p+=46+nl+xl+cl
def get(lo,cs,meth):
    b=rng(lo,30+300+cs); nl,xl=struct.unpack('<HH',b[26:30]); d=b[30+nl+xl:30+nl+xl+cs]
    return zlib.decompress(d,-15) if meth==8 else d
if __name__=='__main__': index(sys.argv[1])
