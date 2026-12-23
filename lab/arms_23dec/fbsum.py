import json,sys,collections
for f in sys.argv[1:]:
    d=collections.defaultdict(list)
    try:
        for l in open(f):
            p=l.split(' ',2)
            if len(p)==3 and p[2].startswith('{'): d[p[0]].append(json.loads(p[2]))
    except FileNotFoundError: continue
    print('==',f)
    for k,rs in d.items():
        nw=[r for r in rs if not r['won']]
        print(f"  {k}: n={len(rs)} won={sum(r['won'] for r in rs)} nonwins={len(nw)} held={sum(r['held'] for r in nw)} fell={sum(r['fell'] for r in rs)} broke_t={[r['t'] for r in nw if not r['held']]} ours_end={[r['ours'] for r in nw]}")
