# plate -> files for the game: colour, depth, how much of the light is sun, the sky's light, and a json with camera and sun
import sys,json,math,numpy as np,OpenEXR,os
from PIL import Image
from view import load
n,dst,name=sys.argv[1:4];os.makedirs(dst,exist_ok=True);J=json.load(open(f'out_{n}.json'));c,z=load(f'out_{n}.exr');h,w=z.shape
s=np.sqrt(np.clip(c/4,0,1));Image.fromarray((s*255+.5).astype('u1')).save(f'{dst}/{name}.webp',quality=int(os.environ.get('Q',88)),method=6)
sky=z>900;d=np.clip(np.log(np.clip(z,10,999)/10)/math.log(100),0,1);d[sky]=1;v=(d*65535).astype('u4');near=z<float(os.environ.get('NEAR',50));v=np.where(near,v,(v>>6)<<6);v[sky]=65535;Image.fromarray(np.stack([v>>8,v&255,v*0],-1).astype('u1')).save(f'{dst}/{name}_z.webp',lossless=True,quality=100,method=6)
k,_=load(f'out_{n}_sky.exr');H,W=k.shape[:2];f=np.asarray(Image.fromarray((np.clip(c.mean(-1),0,8)).astype('f4')).resize((W,H),Image.BOX));q=np.clip(k.mean(-1)/np.maximum(f,1e-3),0,1);Image.fromarray((q*255).astype('u1')).save(f'{dst}/{name}_s.webp',quality=82,method=6)
# sky light, three.js directions, 64 x 32
import subprocess
rgbe=open(f"hd/{J['hdr']}.hdr",'rb').read();i=rgbe.index(b'\n\n')+2;e=rgbe.index(b'\n',i);hh,ww=[int(x) for x in rgbe[i:e].split()[1::2]];p=e+1;a=np.zeros((hh,ww,4),'u1')
for y in range(hh):
    p+=4
    for ch in range(4):
        x=0
        while x<ww:
            b=rgbe[p]
            if b>128: a[y,x:x+b-128,ch]=rgbe[p+1];x+=b-128;p+=2
            else: a[y,x:x+b,ch]=np.frombuffer(rgbe[p+1:p+1+b],'u1');x+=b;p+=1+b
im=a[...,:3].astype('f4')*np.exp2(a[...,3:].astype('f4')-136);im=np.minimum(im,np.array([6,5,4],'f4'))
W2,H2=64,32;u=(np.arange(W2)+.5)/W2;vv=(np.arange(H2)+.5)/H2;th=(u-.5)*2*math.pi;ph=(.5-vv)*math.pi;X=np.cos(th)[None]*np.cos(ph)[:,None];Z=np.sin(th)[None]*np.cos(ph)[:,None];Y=np.repeat(np.sin(ph)[:,None],W2,1);r_=math.radians(J.get('rot',0));bx,by,bz=X*math.cos(r_)+Z*math.sin(r_),X*math.sin(r_)-Z*math.cos(r_),Y;U=np.arctan2(by,-bx)/(2*math.pi)+.5;Vv=np.arcsin(bz)/math.pi+.5
kx=ww//W2;sm=im[:hh//kx*kx,:ww//kx*kx].reshape(hh//kx,kx,ww//kx,kx,3).mean((1,3));e_=sm[np.clip(((1-Vv)*sm.shape[0]).astype(int),0,sm.shape[0]-1),(U*sm.shape[1]).astype(int)%sm.shape[1]]*J['env'];g=np.array(J.get('bounce',[.30,.22,.15]));t=np.clip(-Y*6,0,1)[...,None];e_=e_*(1-t)+g*t
J['sky']=[round(float(q),3) for q in e_.reshape(-1)];json.dump(J,open(f'{dst}/{name}.json','w'))
print({f:os.path.getsize(f'{dst}/{f}')//1024 for f in sorted(os.listdir(dst)) if f.startswith(name)},w,h)
