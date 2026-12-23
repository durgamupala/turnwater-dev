# the air of a place can change without drawing it again: python3 air.py village   (reads pre.sh)
import re,json,sys
s=open('/home/user/bk/pre.sh').read()
for n in sys.argv[1:]:
    a=dict(q.split('=') for q in re.search(r'^'+n+r'\) a="([^"]*)"',s,re.M)[1].split());f=f'/home/user/turnwater-dev/game/public/next/plate/{n}.json';J=json.load(open(f));fl=lambda v:[float(x) for x in v.split(',')]
    J['airD']=float(a.get('D',.0035));J['airC']=fl(a.get('ac','.34,.42,.54'));J['airW']=fl(a.get('aw','2.0,1.1,.52'));J['ex']=float(a.get('ex',.95));json.dump(J,open(f,'w'));print(n,J['airD'])
