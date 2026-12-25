import sys,numpy as np;from PIL import Image,ImageDraw;from g import *
E=[('pelvis','spine_01'),('spine_01','spine_02'),('spine_02','spine_03'),('spine_03','neck_01'),('neck_01','Head')]+[(a+s,b+s) for s in('_l','_r') for a,b in [('clavicle','upperarm'),('upperarm','lowerarm'),('lowerarm','hand'),('thigh','calf'),('calf','foot'),('foot','ball')]]
ks=sys.argv[2].split(',');n=16;C=118;S=Image.new('RGB',(n*C,len(ks)*(C+4)),'white');D=ImageDraw.Draw(S)
for r,k in enumerate(ks):
    k,*w=k.split(':');G=Glb(f'e/{k}.glb');dur=float(G.acc(G.j['animations'][0]['samplers'][0]['input'])[-1,0]);a,b=(float(w[0]),float(w[1])) if w else (0,dur);T=np.linspace(a,b,n);W=G.world(None,T)
    for i in range(n):
        P={q:W[q][i,:3,3] for q in set(sum(E,()))};c=P['pelvis'].copy();h=W['thigh_l'][0,:3,3]-W['thigh_r'][0,:3,3];h[1]=0;h/=np.linalg.norm(h);f=np.array([-h[2],0,h[0]]);f=np.cross(h,[0,1,0])   # f: faces
        v=(-f*.85+h*.5);v/=np.linalg.norm(v)
        pt=lambda p:(i*C+C/2+float((p-c)@v)*52,r*(C+4)+C-6-p[1]*56)
        for x,y in E: D.line([pt(P[x]),pt(P[y])],fill=(200,40,40) if y.endswith('_l') else (40,60,200) if y.endswith('_r') else (0,0,0),width=3)
        q=pt(P['Head']);D.ellipse([q[0]-6,q[1]-14,q[0]+6,q[1]],outline=(0,0,0),width=2);D.text((i*C+2,r*(C+4)+2),f'{k if i==0 else ""} {T[i]:.1f}',fill=(0,0,0))
S.save(sys.argv[1])
