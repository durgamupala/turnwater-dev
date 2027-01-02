"""what the check over all people (bodies.cjs, JSON=) found that nobody has looked at yet: known.py DIR [--keep]   exit code 1 when there is anything new, and then no version goes out.
bodies_known.json holds what was looked at close up and is right (who sits on a moving deck, stands in deep snow or water) ; --keep puts everything of DIR into it: only after looking"""
import glob, json, os, sys
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bodies_known.json'); known = set(json.load(open(K))) if os.path.exists(K) else set(); new = {}; n = 0
for f in sorted(glob.glob(sys.argv[1] + '/*.json')):
    n += 1
    for q in json.load(open(f)):
        if q['k'] == 'ONLADDER': continue
        k = '|'.join([str(q.get('part')), q['k'], str(q.get('who'))])
        if k not in known: new.setdefault(k, q)
if '--keep' in sys.argv: json.dump(sorted(known | set(new)), open(K, 'w'), indent=0); print('known now', len(known | set(new)))
else:
    for k, q in new.items(): print('NEW', k, {a: q[a] for a in q if a not in ('m', 'part', 'k', 'who')})
    print(n, 'missions measured,', len(new), 'new'); sys.exit(1 if new else 0)
