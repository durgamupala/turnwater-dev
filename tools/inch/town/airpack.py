# airpack.py AIRDIR GAMEDIR : light, ground, wall pictures (one picture with many layers), sky and trees for the flight
import numpy as np,sys,os,json,subprocess;from PIL import Image
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','kitchen'));from denoise import clean,fill
A,G=sys.argv[1:3];what=sys.argv[3:] or ['light','ground','walls','sky','moon'];os.makedirs(G,exist_ok=True);W='/home/user/w';E={**os.environ,'LD_LIBRARY_PATH':W+'/ktx/lib'};Image.MAX_IMAGE_PIXELS=None;J=json.load(open(G+'/air.json')) if os.path.exists(G+'/air.json') else {}
def ktx(files,out,srgb=False,mip=True,layers=0,q='2'):
    subprocess.run([W+'/ktx/bin/ktx','create','--format','R8G8B8_SRGB' if srgb else 'R8G8B8_UNORM','--assign-tf','srgb' if srgb else 'linear','--assign-primaries','bt709',*(['--layers',str(layers)] if layers else []),*(['--generate-mipmap'] if mip else []),'--encode','uastc','--uastc-quality',q,'--uastc-rdo','--zstd','18',*files,out],check=True,env=E);print(out,round(os.path.getsize(out)/1e6,2),'MB')
def save(a,p): Image.fromarray(a[::-1]).save(p)
def cube(a,K): v=np.clip(a/K,0,1)**(1/3);return (np.clip(v+np.random.default_rng(3).uniform(-.5,.5,v.shape)/255,0,1)*255+.5).astype('u1')
T='/tmp/airpack';os.makedirs(T,exist_ok=True)
if 'light' in what:   # sky and lamps are weighed here: SKY, LAMPS
    s,l=np.load(A+'/sky.npz'),np.load(A+'/lamps.npz');ws,wl=float(os.environ.get('SKY',.06)),float(os.environ.get('LAMPS',1))
    for k in 'ag':
        m=s[k+'m'];o=0
        for d,w in((s,ws),(l,wl)): a=np.nan_to_num(d[k].astype('f4'));a=np.minimum(a,np.percentile(a[m],99.97));o=o+fill(np.maximum(clean(fill(a,m)),0),m)*w
        K=float(np.percentile(o[m],99.9));J['k_'+k]=K;save(cube(o,K),T+'/l.png');ktx([T+'/l.png'],f'{G}/air_light_{k}.ktx2');print(k,'K',K,'median',np.median(o[m],0))
if 'ground' in what:
    for n in('near','far'): Image.open(f'{W}/town/{n}.png').convert('RGB').resize((2048,2048),Image.LANCZOS).transpose(Image.FLIP_TOP_BOTTOM).save(T+'/g.png');ktx([T+'/g.png'],f'{G}/air_{n}.ktx2',True)
if 'walls' in what:
    L=['stone_wall_03','rustic_stone_wall','medieval_blocks_02','worn_plaster_wall','yellow_plaster','white_rough_plaster','brick_wall_006','clay_roof_tiles_02','clay_roof_tiles_03','roof_slates_02','grey_roof_tiles','weathered_planks','rock_face_03','rocky_terrain_02'];f=[]
    for i,n in enumerate(L): p=f'{T}/w{i}.png';Image.open(f'{W}/ph/tex/{n}_col.jpg').convert('RGB').resize((512,512),Image.LANCZOS).transpose(Image.FLIP_TOP_BOTTOM).save(p);f.append(p)
    Image.new('RGB',(512,512),'white').save(T+'/ww.png');ktx(f+[T+'/ww.png'],G+'/air_walls.ktx2',True,layers=len(L)+1)
if 'sky' in what:   # the sky after sunset, all round
    def rgbe(p):
        b=open(p,'rb').read();i=b.index(b'\n\n')+2;e=b.index(b'\n',i);t=b[i:e].split();h,w=int(t[1]),int(t[3]);p=e+1;o=np.empty((h,w,4),'u1')
        for y in range(h):
            p+=4
            for c in range(4):
                x=0
                while x<w:
                    n=b[p];p+=1
                    if n>128: o[y,x:x+n-128,c]=b[p];p+=1;x+=n-128
                    else: o[y,x:x+n,c]=np.frombuffer(b,'u1',n,p);p+=n;x+=n
        return o[...,:3].astype('f4')*np.ldexp(1.,o[...,3:].astype(int)-136)
    a=rgbe(W+'/ph/hdri/qwantani_dusk_2_puresky.hdr');a=np.minimum(a,np.percentile(a,99.9));K=float(a.max());J['k_sky']=K;print('sky',a.shape,K,a.mean((0,1)),a[int(a.shape[0]*.47)].mean(0));v=cube(a,K);Image.fromarray(v[::-1]).save(T+'/s.png');ktx([T+'/s.png'],G+'/air_sky.ktx2',mip=False)
if 'moon' in what:
    d=np.load(W+'/town/moon/moon.npz');a=fill(np.nan_to_num(d['im'].astype('f4')),d['m']);K=float(np.percentile(a[d['m']],99.9));J['k_moon']=K;Image.fromarray(cube(a,K)[::-1]).resize((1024,1024),Image.LANCZOS).save(T+'/m.png');ktx([T+'/m.png'],G+'/air_moon.ktx2');J['moon_lights']=json.load(open(W+'/town/moon/moon_lights.json'))
sp=json.load(open(W+'/town/spots.json'));J.update(lamps=sp['lamps'],trees=[[round(v,1) for v in t] for t in sp['trees']],chim=sp['chim']);json.dump(J,open(G+'/air.json','w'))
