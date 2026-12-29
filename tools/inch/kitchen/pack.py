# pack.py WORK GAMEDIR [name...] : pictures for the graphics chip (KTX2) and materials.json
import json,sys,os,subprocess,hashlib,numpy as np,concurrent.futures as cf;from PIL import Image
W,G=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]);only=sys.argv[3:];os.makedirs(G,exist_ok=True);tab=json.load(open(W+'/materials.json'));K=W+'/ktx/bin/ktx';env=dict(os.environ,LD_LIBRARY_PATH=W+'/ktx/lib')
SIZE={'clutter':2048,'floorscrub':2048,'coated_pine':1024,'pine':1024,'wood_floor_worn':2048,'wood_table_worn':1024,'plastered_wall':1024,'wood_planks':1024,'rough_wood':1024,'rough_linen':512,'poly_wool_herringbone':512,'hessian_230':512,'shell':1024,'breads':1024,'cloths':1024,'wooden_cutting_board':1024,'wooden_broom':512,'wicker_basket_01':512,'crumb':512}
jobs={}
def want(p,kind):
    b=os.path.basename(p);k=next((v for n,v in sorted(SIZE.items(),key=lambda q:-len(q[0])) if b.startswith(n)),512)
    if kind=='arm': k=min(k//2,1024) if k>512 else 256
    n=b.rsplit('.',1)[0].replace('_1k','').replace('_diff','_col').replace('_nor_gl','_nor');n=n if n.endswith(kind) else n+'_'+kind;jobs[n]=(p,kind,k);return n
out={}
for m,d in tab.items():
    q={k:v for k,v in d.items() if k in('tint','rough','metal','emit','power','bump','metalmap')}
    for k in('col','nor','arm'):
        if k in d and os.path.exists(d[k]): q[k]=want(d[k],k)
    out[m]=q
def run(n):
    p,kind,k=jobs[n];im=Image.open(p).convert('RGB');s=k/max(im.size)
    if s<1: im=im.resize((round(im.size[0]*s)//4*4,round(im.size[1]*s)//4*4),Image.LANCZOS)
    t=f'{W}/tmp_{n}.png'
    if kind=='nor': a=np.asarray(im,'f4')/127.5-1;a/=np.linalg.norm(a,axis=-1,keepdims=True)+1e-6;im=Image.fromarray(((a+1)*127.5+.5).clip(0,255).astype('u1'))
    im.save(t);f=f'{G}/{n}.ktx2';fmt='R8G8B8_SRGB' if kind=='col' else 'R8G8B8_UNORM'
    enc=['--encode','uastc','--uastc-quality','1','--uastc-rdo','--uastc-rdo-l',('.6' if kind!='col' else '.8'),'--zstd','18'] if kind!='arm' and k>=512 else ['--encode','basis-lz','--clevel','2','--qlevel','200']
    r=subprocess.run([K,'create','--format',fmt,'--assign-tf','srgb' if kind=='col' else 'linear','--generate-mipmap',*enc,t,f],env=env,capture_output=True,text=True);os.remove(t)
    if r.returncode: print(n,r.stderr[:300])
    return os.path.getsize(f)
L=[n for n in jobs if not only or n in only]
with cf.ThreadPoolExecutor(3) as ex: s=sum(ex.map(run,L))
json.dump(out,open(G+'/materials.json','w'),separators=(',',':'));print(len(L),'pictures',round(s/1e6,1),'MB')
