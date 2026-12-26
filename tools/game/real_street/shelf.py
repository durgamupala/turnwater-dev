"""lays the bakery's loaves the way a baker does: touching here, a gap there, one turned, one on its side. Writes `now` beside each old place in breads.json (the old place still cuts the plain loaf out of the room).
No two loaves cross: their outlines from above are tested against each other, the wall and the uprights."""
import json,math,random,sys
f=sys.argv[1]; L=json.load(open(f)); R=random.Random(23)
for q in L: q.pop('now',None); q.pop('sold',None)
def corners(x,z,a,l,w): c,s=math.cos(a),math.sin(a); return [(x+c*i*l/2+s*j*w/2,z-s*i*l/2+c*j*w/2) for i,j in((1,1),(1,-1),(-1,-1),(-1,1))]
def cross(A,B):
    for P in(A,B):
        for k in range(4):
            n=(P[k][1]-P[(k+1)%4][1],P[(k+1)%4][0]-P[k][0]); a=[p[0]*n[0]+p[1]*n[1] for p in A]; b=[p[0]*n[0]+p[1]*n[1] for p in B]
            if max(a)<=min(b) or max(b)<=min(a): return False
    return True
bays={}
for i,q in enumerate(L):
    if 10.3<q['at'][2]<10.6: bays.setdefault((q['at'][1],0 if q['at'][0]<11.35 else 1 if q['at'][0]<12.75 else 2),[]).append(i)
sold=side=0
for key,I in sorted(bays.items()):
    ext=lambda q:(q['size'][0] if q['along']=='s' else q['size'][2])/2
    lo=min(L[i]['at'][0]-ext(L[i]) for i in I)-.02; hi=max(L[i]['at'][0]+ext(L[i]) for i in I)+.02; best=None
    for t in range(6000):
        K=I[:]; drop=set()
        if key[0]>1.3 and len(K)>3:
            for _ in range(1 if len(K)<6 else R.choice((1,2,2,3))): drop.add(R.choice(K))
        x=lo+R.uniform(0,.03); P=[]; ok=True; B=[]; tip=None
        tins=[i for i in K if L[i]['kind']=='tin' and i not in drop]
        # a loaf on its side showed its flank stretched: none lie so
        for i in K:
            q=L[i]; l,h,w=q['size']; l*=R.uniform(.93,1.0); w*=R.uniform(.95,1.02); h*=R.uniform(.92,1.06)
            if i in drop: x+=R.uniform(.03,.16); continue
            k=q['kind']; turned=k=='round'; a=R.uniform(0,6.28) if turned else math.pi/2+R.choice((0,math.pi))+R.gauss(0,.05 if k=='tin' else .13)
            on=i==tip; W=h if on else w; z=q['at'][2]+R.gauss(0,.012); g=R.uniform(0,.005) if R.random()<.55 else R.uniform(.008,.05)
            if turned: d=max(l,w); wide=d
            else: wide=abs(math.cos(a))*l+abs(math.sin(a))*W
            wide*= 1 if turned else .985; x+=g; c=corners(x+wide/2,z,0 if turned else a,(d if turned else l)*(.94 if turned else .97),(d if turned else W)*(.94 if turned else .97)); x+=wide-(0 if turned else .012)
            if any(cross(c,o) for o in B) or x>hi or min(p[1] for p in c)<10.215 or max(p[1] for p in c)>10.605: ok=False; break
            B.append(c); P.append((i,dict(at=[round((x+(0 if turned else .012)-wide/2),4),q['at'][1],round(z,4)],size=[round(l,4),round(h,4),round(w,4)],yaw=round(a,4),**({'side':1} if on else {}))))
        if ok and (best is None or len(P)>=len(best)) : best=P
        if best and t>300: break
    if not best: print('kept as it was',key); continue
    done={i for i,_ in best}
    for i,n in best: L[i]['now']=n; side+='side' in n
    for i in I:
        if i not in done: L[i]['sold']=1; sold+=1
for q in L:
    if 'now' in q: q['now']['at'][2]=round(q['now']['at'][2]-.005,4)   # a finger's breadth off the wall
print(sold,'sold',side,'on their side',sum('now' in q for q in L),'laid'); json.dump(L,open(f,'w'),separators=(',',':'))
