from mhr import *
P=[pose(kneeL=45),pose(kneeL=90,hipL=60),pose(kneeL=140,hipL=110),pose(hipL=115,hipR=115,kneeL=140,kneeR=140,ankL=-25,ankR=-25,sp0=15,sp1=15,sp2=15,hipLs=15,hipRs=15),pose(elbL=70),pose(elbL=110)]
it=[]
for c in(False,True):
    V,s=run(np.array(P),cor=c)
    for i,v in enumerate(V):
        m=save(v,f'/tmp/vw/m{int(c)}{i}.bin'); j=s[i][:,:3]/100
        at=(j[3] if i<3 else j[1] if i==3 else j[76]).tolist(); it.append(dict(m,az=90 if i<4 else 40,d=1.4 if i<3 else 2.6 if i==3 else 1.1,at=at))
sheet(it,'/tmp/vw/t1.jpg',6,360,420)
