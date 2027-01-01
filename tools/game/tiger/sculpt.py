"""Madam the tiger, mission 57: her shape out of muscles as round bodies that flow into one another. Metres, z forward, y up, left half mirrored.
   python sculpt.py OUT.npz [cell in metres]"""
import sys,numpy as np
from skimage import measure
H=float(sys.argv[2]) if len(sys.argv)>2 else .005
X0,X1,Y0,Y1,Z0,Z1=0,.40,-.03,1.20,-1.52,1.24
xs=np.arange(X0,X1,H,np.float32);ys=np.arange(Y0,Y1,H,np.float32);zs=np.arange(Z0,Z1,H,np.float32)
D=np.full((len(xs),len(ys),len(zs)),9,np.float32)
def box(lo,hi,pad):
    s=[]
    for a,l,h in zip((xs,ys,zs),lo,hi): s.append(slice(max(0,np.searchsorted(a,l-pad)),min(len(a),np.searchsorted(a,h+pad)+1)))
    return tuple(s)
def grid(s): return np.meshgrid(xs[s[0]],ys[s[1]],zs[s[2]],indexing='ij',sparse=True)
def smin(a,b,k):
    h=np.clip(k-np.abs(a-b),0,None)/k; return np.minimum(a,b)-h*h*k*.25
def put(s,d,k,cut=False):
    D[s]= -smin(-D[s],d,k) if cut else smin(D[s],d,k)
G=1.0;C0=np.array((0,.93,.80))
def cap(a,b,ra,rb,k=.05,f=(1,1,1),cut=False):
    """a limb from a to b, thick ra to rb; f squeezes it"""
    a=(np.array(a,float)-C0)*G+C0;b=(np.array(b,float)-C0)*G+C0;ra*=G;rb*=G;k*=G;r=max(ra,rb)/min(f)
    s=box(np.minimum(a,b)-r,np.maximum(a,b)+r,2.5*k+.06);x,y,z=grid(s);d=b-a;L=(d**2).sum()
    t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1]+(z-a[2])*d[2])/L,0,1)
    q=np.sqrt(((x-a[0]-t*d[0])*f[0])**2+((y-a[1]-t*d[1])*f[1])**2+((z-a[2]-t*d[2])*f[2])**2)-(ra+(rb-ra)*t)
    put(s,q.astype(np.float32),k,cut)
def ell(c,r,k=.05,pitch=0,yaw=0,roll=0,cut=False):
    c=(np.array(c,float)-C0)*G+C0;r=np.array(r,float)*G;k*=G;m=r.max();s=box(c-m,c+m,2.5*k+.06);x,y,z=grid(s);x=x-c[0];y=y-c[1];z=z-c[2]
    cy,sy=np.cos(yaw),np.sin(yaw);x,z=x*cy-z*sy,x*sy+z*cy
    cp,sp=np.cos(pitch),np.sin(pitch);y,z=y*cp+z*sp,-y*sp+z*cp
    cr,sr=np.cos(roll),np.sin(roll);x,y=x*cr+y*sr,-x*sr+y*cr
    p=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2)+1e-6;g=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2)+1e-6
    put(s,np.maximum(p*(p-1)/g,(p-1)*r.min()).astype(np.float32),k,cut)
# --- trunk
ell((0,.690,.30),(.190,.235,.30),.02,.06)          # ribs
ell((0,.665,.02),(.200,.200,.34),.10)              # belly barrel
ell((0,.700,-.28),(.165,.175,.28),.10,-.05)        # loin
ell((0,.725,-.52),(.170,.165,.23),.10,.12);ell((0,.800,-.62),(.085,.085,.13),.10,.5)         # croup
cap((0,.875,.40),(0,.840,.02),.060,.060,.09);cap((0,.840,.02),(0,.860,-.44),.060,.066,.09)  # back line
ell((.050,.875,.33),(.050,.080,.11),.07)           # withers, the blade's top
ell((0,.560,.47),(.120,.130,.11),.09)              # breast
cap((0,.495,.10),(0,.535,-.30),.075,.06,.10)       # belly skin
# --- neck
cap((0,.790,.36),(0,.905,.74),.185,.135,.12,(1.15,1,1));cap((0,.640,.44),(0,.85,.77),.135,.095,.14);ell((0,.70,.55),(.115,.15,.12),.14,-.5)

# --- front leg
cap((.085,.860,.30),(.145,.640,.440),.070,.085,.08,(1.25,1,1))   # blade
cap((.145,.640,.430),(.158,.495,.295),.085,.080,.07)             # upper arm
ell((.160,.565,.315),(.060,.105,.085),.05,.5)                    # triceps
cap((.156,.480,.305),(.134,.150,.352),.074,.050,.05)
ell((.150,.420,.335),(.058,.10,.064),.04)
ell((.134,.160,.350),(.052,.060,.050),.05)                       # wrist
cap((.134,.150,.355),(.136,.062,.392),.050,.053,.05)
ell((.136,.048,.408),(.064,.046,.084),.035)
for a,zz in((-.041,.452),(-.0145,.476),(.0145,.476),(.041,.452)): ell((.136+a,.036,zz),(.0205,.034,.036),.010)
for a in(-.028,0,.028): cap((.136+a,.066,.505),(.136+a,.022,.512),.0035,.0035,.010,cut=True)
ell((.100,.150,.325),(.014,.02,.014),.015)                       # dew claw
# --- hind leg
ell((.105,.700,-.500),(.105,.170,.165),.07,.25)                  # thigh
cap((.110,.660,-.470),(.158,.470,-.345),.118,.078,.06)
ell((.140,.560,-.440),(.072,.140,.115),.05,.35)
cap((.155,.470,-.360),(.140,.300,-.580),.080,.046,.06)           # shank
ell((.148,.415,-.460),(.050,.095,.060),.04,.8)                   # calf
cap((.140,.300,-.630),(.139,.235,-.648),.038,.040,.05);cap((.141,.330,-.570),(.139,.255,-.640),.044,.041,.05) # hock
cap((.139,.255,-.640),(.137,.070,-.580),.042,.046,.05)
ell((.137,.046,-.545),(.056,.042,.084),.03)
for a,zz in((-.036,-.497),(-.0125,-.476),(.0125,-.476),(.036,-.497)): ell((.137+a,.034,zz),(.0185,.031,.033),.010)
for a in(-.0245,0,.0245): cap((.137+a,.062,-.448),(.137+a,.02,-.442),.0035,.0035,.010,cut=True)
# --- tail: hangs down, its end turned up
T=[(.835,-.66),(.770,-.79),(.640,-.875),(.480,-.920),(.335,-.975),(.235,-1.065),(.200,-1.18),(.225,-1.30),(.285,-1.39)]
R=[.066,.052,.045,.042,.040,.039,.038,.036,.027]
from scipy.interpolate import CubicSpline
u=np.arange(9);cs=CubicSpline(u,np.c_[T,R]);Q=cs(np.linspace(0,8,41))
for i in range(40): cap((0,*Q[i,:2]),(0,*Q[i+1,:2]),Q[i,2],Q[i+1,2],.06 if i<7 else .012)
# --- head
G=1.15
ell((0,.985,.865),(.112,.100,.125),.05)                          # skull
ell((0,1.030,.840),(.070,.055,.085),.04)                         # crown
ell((.070,.945,.885),(.066,.078,.090),.04)                       # cheek
ell((.100,.905,.835),(.050,.090,.050),.045,-.25,.3)              # ruff
ell((.085,.850,.840),(.046,.062,.048),.04)                       # lower ruff
cap((0,1.010,.945),(0,.970,1.080),.050,.034,.035,(1.0,1,1))      # bridge of the nose
ell((.032,.932,1.058),(.037,.034,.050),.026)                     # muzzle, each side
ell((0,.935,1.035),(.050,.040,.055),.03)
ell((0,.886,1.034),(.032,.024,.046),.022)                        # chin
cap((0,.880,1.02),(.045,.872,.90),.034,.045,.035)                # jaw
ell((.050,1.018,.955),(.034,.015,.026),.022,.45,.30,.22)                 # brow
ell((0,.957,1.098),(.0215,.0135,.012),.010)                      # nose leather
ell((.0125,.9525,1.110),(.0050,.0038,.008),.005,0,.4,cut=True)   # nostril
cap((0,.944,1.108),(0,.917,1.104),.0022,.0022,.007,cut=True)     # split lip
cap((0,.914,1.100),(.034,.903,1.080),.0026,.003,.008,cut=True);cap((.034,.903,1.080),(.064,.912,1.000),.003,.003,.009,cut=True)  # mouth line
ell((.0520,.9915,.9830),(.0230,.0145,.0230),.009,.10,.45,.30,cut=True)  # eye socket
cap((.033,.982,1.002),(.0235,.970,1.020),.0042,.003,.010,cut=True) # tear line
# lids, a rim round the eye
for a in np.linspace(0,2*np.pi,25)[:-1]:
    ca,sa=np.cos(a),np.sin(a);u=ca*.0262;v=(sa*(.0105+.0030*ca) if sa>0 else sa*.0140)+ca*.0075
    ell((.0520+u*.90,.9915+v,.9890-u*.42-abs(sa)*.0015),(.0066,.0058 if sa>0 else .0048,.0070 if sa>0 else .0060),.007)
# ears: a rounded cup
ell((.093,1.075,.825),(.046,.055,.020),.022,-.20,.30,-.42);ell((.098,1.078,.846),(.031,.040,.017),.014,-.20,.30,-.42,cut=True)
# --- mirrored
import trimesh
V,F,N,_=measure.marching_cubes(np.concatenate([D[:0:-1],D]),0,spacing=(H,H,H));V+=np.array([-xs[-1],ys[0],zs[0]])
A=trimesh.Trimesh(V,F,process=False)
n=np.cross(A.vertices[A.faces[:,1]]-A.vertices[A.faces[:,0]],A.vertices[A.faces[:,2]]-A.vertices[A.faces[:,0]])
if (A.vertices[A.faces[:,0]]*n).sum()<0: A.faces=A.faces[:,::-1]
P=sorted(A.split(only_watertight=False),key=lambda q:-len(q.faces));print([len(p.faces) for p in P][:6]);A=P[0]
np.savez(sys.argv[1],v=A.vertices,f=A.faces);print('verts',len(A.vertices),'tris',len(A.faces),'watertight',A.is_watertight,A.bounds.round(2).tolist())
