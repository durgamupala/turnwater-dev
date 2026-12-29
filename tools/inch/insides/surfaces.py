# pictures of surfaces all insides share: surfaces.py WORK GAMEDIR -> surfaces.ktx2, one layer each, 1024. Each is made of middling brightness (mean .5): the colour comes from the room
import sys,os,subprocess,numpy as np;from PIL import Image;from scipy.ndimage import gaussian_filter as G
W,O=sys.argv[1],sys.argv[2];T=W+'/ph/tex/';N=1024;lum=np.array([.3,.59,.11]);r=np.random.default_rng(4)
# name: picture, how much of its own colour stays, contrast, how far brightness is evened out (pixels), how much the hollows darken it
S=dict(plaster=(T+'plastered_wall',.6,1.2,120,.5),brick=(T+'red_brick_03',.8,1.,300,.5),whitebrick=(T+'red_brick_03',.12,.55,200,.35),floor=(W+'/made/floorscrub',.35,1.0,300,0),planks=(T+'weathered_planks',.45,1.,300,.5),pine=(W+'/made/pine',.4,1.0,300,0),darkwood=(T+'rough_wood',.5,.9,300,.5),paint=(W+'/made/sage',.4,.9,120,0),iron=(W+'/made/iron',.2,.35,60,0),rivet=(T+'green_metal_rust',.45,.7,200,.6),rust=(T+'rust_coarse_01',.8,1.,200,.5),steel=(W+'/made/grey_steel',.3,.8,200,0),brass=(W+'/made/brass',.4,.8,200,0),linen=(T+'rough_linen',.5,1.,200,.8),wool=(T+'poly_wool_herringbone',.4,1.,200,.8),tiles=('tiles',0,1,0,0),concrete=(T+'concrete_floor_worn_001',.6,1.1,200,.5),leather=(T+'brown_leather',.5,.8,200,.7),paper=('paper',0,1,0,0),coal=(T+'rocks_ground_05',.1,1.3,200,1.),glaze=('glaze',0,1,0,0))
LAYER={n:i for i,n in enumerate(S)}
def op(p): return np.asarray(Image.open(p).convert('RGB').resize((N,N),Image.LANCZOS),'f4')/255
def nz(s,a=1): v=G(r.standard_normal((N,N)),(s,s*a),mode='wrap');return v/v.std()
def make(n):
    p,sat,con,big,cav=S[n];yy,xx=np.mgrid[:N,:N]/N
    if n=='tiles':
        k=6;u,v=(xx*k)%1,(yy*k)%1;j=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))<.012;ix=(np.floor(xx*k)+np.floor(yy*k)*k).astype(int);t=r.normal(1,.05,36)[ix]*np.where((np.floor(xx*k)+np.floor(yy*k))%2,1.06,.88);c=np.repeat((.55*t*(1+.035*nz(30)+.03*nz(3)+.03*nz(.8)))[...,None],3,2);c=np.where(j[...,None],.27,c)
    elif n=='glaze':   # white wall tiles, half a tile shifted from row to row
        k=8;row=np.floor(yy*k*1.0);u=(xx*k/2+.5*(row%2))%1;v=(yy*k)%1;e=np.minimum(np.minimum(u,1-u)*2,np.minimum(v,1-v));t=r.normal(1,.025,(k,k))[row.astype(int)%k,(np.floor(xx*k/2+.5*(row%2)).astype(int))%4];c=np.repeat((.55*t*(1+.02*nz(20)+.012*nz(4)))[...,None],3,2);c*=1+.10*np.clip(1-e/.05,0,1)[...,None]*np.where(v>.5,1,-1)[...,None];c=np.where((e<.017)[...,None],.36,c)
    elif n=='paper': c=np.repeat((.5*(1+.03*nz(40)+.02*nz(1)+.015*nz(4)))[...,None],3,2)*np.array([1.02,1,.95])
    else:
        c=op(p+('_col.jpg' if os.path.exists(p+'_col.jpg') else '_col.png'))
        if cav and os.path.exists(p+'_arm.jpg'): c=c*(1-cav+cav*op(p+'_arm.jpg')[...,:1])
        if cav and os.path.exists(p+'_nor.jpg'): q=op(p+'_nor.jpg')*2-1;c=c*(1+.35*cav*(q[...,1:2]-q[...,1:2].mean()))     # a little light from above, so that joints and dents read
        l=(c@lum)[...,None];lo=G(l[...,0],big,mode='wrap')[...,None];c=.5*(l/lo)**con*((c/(l+1e-3)-1)*sat+1)
    c=np.clip(c,0,1);return np.clip(c/(c@lum).mean()*.5,0,1)
if __name__=='__main__':
    D=W+'/ins';F=[]
    for n in S: f=f'{D}/s_{n}.png';Image.fromarray((make(n)*255+.5).astype('u1')).save(f);F.append(f)
    if len(sys.argv)>3: sys.exit()
    print(subprocess.run([W+'/ktx/bin/ktx','create','--assign-tf','srgb','--generate-mipmap','--encode','basis-lz','--clevel','2','--qlevel','255','--format','R8G8B8_SRGB','--layers',str(len(F)),*F,O+'/surfaces.ktx2'],env=dict(os.environ,LD_LIBRARY_PATH=W+'/ktx/lib'),capture_output=True,text=True).stderr);print(len(F),os.path.getsize(O+'/surfaces.ktx2')/1e6,'MB')
