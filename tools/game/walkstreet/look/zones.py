import sys,json; sys.path.insert(0,'/tmp/st/tools/game/walkstreet'); from plan import rows
Z=[]
for h in rows():
    k=h.get('look');
    if not k: continue
    z,L,sd=h['z'],h['L'],'far' if h['s']>0 else 'near'; Z.append((sd,'pipe',z+L-.16-.13,z+L-.16+.13,round(z,1)))
    if h['shop']:
        d=k.get('door',4.16); p1,p2=d-.86,d+.86; Z.append((sd,'door',z+d-.8,z+d+.8,round(z,1)))
        if p1>1.4: Z.append((sd,'shopwin',z+.55,z+p1-.13,round(z,1)))
        if L-p2>1.4: Z.append((sd,'shopwin',z+p2+.13,z+L-.55,round(z,1)))
    else:
        o=k['home']; n=o.get('bays',3)
        for i in range(n):
            u=z+L*(i+.5)/n
            if i==o['door']: w=o.get('door_w',1.12)/2+.3; Z.append((sd,'door',u-w,u+w,round(z,1)))
            else: w=.52+(.52 if o.get('shutters') else .15); Z.append((sd,'win',u-w,u+w,round(z,1)))
for q in sorted(Z,key=lambda q:(q[0],q[2])): print(q[0],q[1],round(q[2],2),round(q[3],2),'house',q[4])
json.dump(Z,open('/tmp/w5/hs/zones.json','w'))
