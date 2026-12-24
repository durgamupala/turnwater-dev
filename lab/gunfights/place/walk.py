# the way out of the kitchen: the door opens, the eye walks out and rises to the place the fight is seen from. Run by st.py with walk=<frames to draw, or all>
# The closed door in full sharpness: st.py ... h=1760 walk=0,1, pack that as the film, `node lab/gunfights/walk.cjs <street> <out> 528 960 door`, keep it as door_u.webp (sideways h=900, 1000 390, door_w.webp), then put the real film back.
N=80
def pch(xs,ys,x): # smooth through the points, flat at both ends, never overshoots
    n=len(xs);h=[xs[i+1]-xs[i] for i in range(n-1)];d=[(ys[i+1]-ys[i])/h[i] for i in range(n-1)];m=[0.]*n
    for i in range(1,n-1): m[i]=0 if d[i-1]*d[i]<=0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i])
    i=max(0,min(n-2,sum(x>=q for q in xs)-1));t=(x-xs[i])/h[i];return ys[i]*(1+2*t)*(1-t)**2+h[i]*m[i]*t*(1-t)**2+ys[i+1]*t*t*(3-2*t)+h[i]*m[i+1]*t*t*(t-1)
FV=float(A.get('fov',36));END=math.degrees(math.atan2(ey-ly,lz-ez));DZ=-28.6
def at(f):
    t=f/(N-1);z=pch([0,.2,.5,.72,1],[-32.2,-31.7,-28.9,-26.0,ez],t);y=pch([0,.46,.56,.75,1],[1.62,1.64,1.72,3.3,ey],t);bob=math.sin(t*math.pi*2*3.2)*.022*max(0,1-abs(t-.4)/.3)
    return dict(e=[.05*math.sin(t*6.3)*(1-t),y+bob,z],p=pch([0,.5,1],[1.0,1.5,END],t),f=pch([0,.45,1],[FV*1.42,FV*1.38,FV],t),door=pch([0,.07,.36,.5,1],[0,0,96,104,104],t))
if GW<=9: ground(-GW,GW,-28.4,-16.96,.05,'gb',.075)
else: ground(-60,60,-28.4,-16.96,.08,'gb',.075)
g=MB();w,h_,x1=.62,2.35,2.6;zb=-34.
wall='wall1' if 'wall1' in MA else 'stone'
for a,b in((-x1,-w-.09),(w+.09,x1)): g.box(W((a+b)/2,1.6,DZ),(b-a,.3,3.2),wall)
g.box(W(0,(h_+.09+3.2)/2,DZ),(2*w+.2,.3,3.2-h_-.09),wall)
for s in(-1,1): g.box(W(s*x1,1.6,(DZ+zb)/2),(.2,DZ-zb+.3,3.2),wall);g.box(W(s*(w+.045),h_/2-.002,DZ),(.09,.36,h_),'wood');g.box(W(s*(w+.13),h_/2+.024,DZ-.17),(.15,.04,h_+.048),'wood')
g.box(W(0,h_+.045,DZ),(2*w+.18,.36,.09),'wood');g.box(W(0,h_+.13,DZ-.17),(2*w+.4,.04,.16),'wood')
g.box(W(0,3.25,(DZ+zb)/2),(2*x1+.2,DZ-zb+.6,.12),wall);g.box(W(0,1.6,zb),(2*x1,.2,3.3),wall);g.box(W(0,-.02,(DZ+zb)/2),(2*x1,DZ-zb+.3,.12),'pale');g.box(W(0,.06,DZ),(2*w+.1,.42,.07),'stone')
g.done('porch',.006)
# the leaf: five boards, three rails, an iron latch, hung on the left, pushed outward
g=MB();lw=2*w-.03
for i in range(5): g.box(((i+.5)*lw/5,0,h_/2+.03),(lw/5-.008,.035,h_-.07),'wood')
for y in(.32,1.12,2.05): g.box((lw/2,-.035,y),(lw-.06,.04,.13),'wood')
g.box((lw-.09,-.06,1.12),(.05,.02,.2),'iron');g.box((lw-.14,-.09,1.15),(.16,.02,.028),'iron')
leaf=g.done('leaf',.004);leaf=leaf or bpy.data.objects['leaf'];leaf.location=W(-w+.015,0.02,DZ+.02)
ld=bpy.data.lights.new('in','AREA');ld.energy=float(A.get('in',26));ld.size=1.2;ld.color=(1,.86,.7);lo=O.new('in',ld);sc.collection.objects.link(lo);lo.location=W(1.7,2.6,-33.2);lo.rotation_euler=(W(-.2,1.1,DZ)-lo.location).to_track_quat('-Z','Y').to_euler()
r.use_persistent_data=True;ids=range(N) if A['walk']=='all' else [int(q) for q in A['walk'].split(',')];os.makedirs(B+'walk_'+A['o'],exist_ok=True)
json.dump([at(f) for f in range(N)],open(B+'walk_'+A['o']+'/path.json','w'))
c.max_bounces=6;c.diffuse_bounces=4
for f in ids:
    fn=B+f"walk_{A['o']}/{f:03d}.exr"
    if os.path.exists(fn) and 'again' not in A: continue
    k=at(f);p=math.radians(k['p']);cam.location=W(*k['e']);cam.rotation_euler=Vector((0,math.cos(p),-math.sin(p))).to_track_quat('-Z','Y').to_euler() if W(0,0,1).y>0 else Vector((0,-math.cos(p),-math.sin(p))).to_track_quat('-Z','Y').to_euler()
    cd.lens=12/math.tan(math.radians(k['f'])/2);cd.clip_start=.02;leaf.rotation_euler=(0,0,math.radians(k['door'])*(1 if W(0,0,1).y>0 else -1));r.filepath=fn;bpy.ops.render.render(write_still=True)
