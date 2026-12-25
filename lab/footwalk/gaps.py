# /tmp/through.json (from through.cjs) -> boxes in game/src/foot/gaps.json. gaps.py [add]: adds to what is there
import json,re,sys
c=json.load(open('/tmp/through.json')); F='src/foot/gaps.json'; old=json.load(open(F)); G={'a':set(),'b':set(),'f':set()}
for s,w,n in c:
    if re.search(r'grass|shrub|nettle|leaves|door_street|door_lane|\[ 1280\]|weed|fern|church',n) or ('[ 132]' in n and w>-100): continue
    G['b' if n.startswith('building') else 'f' if 42<s/10<46.5 and abs(w)<30 else 'a'].add((s,w))
out={}
for k,S in G.items():
    S=set(S); R=[]
    while S:
        s,w=min(S)
        def grow(first):
            a=b=1
            full=lambda a,b: all((s+i,w+j) in S for i in range(a) for j in range(b))
            for d in (first,1-first):
                while full(a+(d==0),b+(d==1)): a+=d==0; b+=d==1
            return a,b
        a,b=max(grow(0),grow(1),key=lambda t:t[0]*t[1])
        S-={(s+i,w+j) for i in range(a) for j in range(b)}
        R.append([round((s+(a-1)/2)/10,2),round((w+(b-1)/2)/10,2),round(a/20+.01,2),round(b/20+.01,2)])
    out[k]=(old[k] if 'add' in sys.argv else [])+R
json.dump(out,open(F,'w'),separators=(',',':')); print({k:len(v) for k,v in out.items()})
