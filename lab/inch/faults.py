#!/usr/bin/env python3
"""The one fault list. One file per place, written only by the checker of that place.
faults.py add PLACE SCENE OWNER "what, where, how much, when, how to see it"
faults.py set ID open|mended|gone "commit or note"      (gone = checked again and really gone)
faults.py rank 1-5 ID...   (1 cannot be finished, 2 goes through or shakes or held by nobody, 3 looks unfinished, 4 speed and memory, 5 words)
faults.py list [PLACE]      faults.py page   (writes LIST.md)"""
import sys, os, json, glob, time
D = os.environ.get('FAULTS', '/mnt/project-files/turnwater/an_inch/checks/faults/')
def load(p):
    try: return json.load(open(f'{D}/{p}.json'))
    except FileNotFoundError: return []
def save(p, l):
    t = f'{D}/{p}.json'; open(t, 'w').write(json.dumps(l, indent=1, ensure_ascii=False))
def every(): return [x for f in sorted(glob.glob(D + '/*.json')) for x in json.load(open(f))]
a = sys.argv[1:]
now = time.strftime('%d %b %H:%M', time.gmtime(time.time() + 4 * 3600))
if a[0] == 'add':
    p, sc, who, what = a[1:5]; l = load(p); i = f'{p}-{len(l) + 1}'
    l.append(dict(id=i, place=p, scene=sc, owner=who, fault=what, state='open', at=now, note='')); save(p, l); print(i)
elif a[0] == 'set':
    p = a[1].rsplit('-', 1)[0]; l = load(p)
    for x in l:
        if x['id'] == a[1]: x.update(state=a[2], at=now, note=a[3] if len(a) > 3 else x['note'])
    save(p, l)
elif a[0] == 'list':
    for x in every():
        if len(a) < 2 or x['place'] == a[1]: print(x['id'], x['scene'], x['state'], x['owner'], '|', x['fault'], '|', x['note'])
elif a[0] == 'rank':
    for i in a[2:]:
        p = i.rsplit('-', 1)[0]; l = load(p)
        for x in l:
            if x['id'] == i: x['rank'] = int(a[1])
        save(p, l)
elif a[0] == 'page':
    PART = {f'S{n}' for n in range(1, 12)}
    R = {1: 'cannot be finished', 2: 'goes through, shakes, held by nobody', 3: 'looks unfinished or wrong', 4: 'speed, memory', 5: 'words'}
    import re
    first = lambda x: x['place'] in ('s01_07', 's08_14') and bool(PART & set(re.split(r'[ ,]+', x['scene']))) or 'all' == x['scene']
    l = every(); key = lambda x: (x['state'] == 'gone', x.get('rank', 3), x['state'] == 'mended', x['place'], int(x['id'].rsplit('-', 1)[1]))
    n = lambda l, s: sum(x['state'] == s for x in l)
    o = [f'# An Inch: the one fault list\n\nWritten {now} Dubai. {len(l)} faults: {n(l, "open")} open, {n(l, "mended")} said to be mended and not looked at again, {n(l, "gone")} gone.\nWorst first. Only the owner mends a fault; somebody who neither built nor mended it looks again. Every fault names the commit it was seen on.\n']
    if os.path.exists(D + '/INTRO.md'): o.append(open(D + '/INTRO.md').read())
    for t, g in (('Part one, S1 to S11', [x for x in l if first(x)]), ('Waiting: everything later, battles and city', [x for x in l if not first(x)])):
        o.append(f'\n# {t}\n')
        for r in sorted({x.get('rank', 3) for x in g}):
            o.append(f'\n## {r} {R[r]}\n\n| Fault | Scene | What | Who mends it | State |\n|---|---|---|---|---|')
            for x in sorted((x for x in g if x.get('rank', 3) == r), key=key): o.append('| ' + ' | '.join(str(s).replace('|', '/').replace('\n', ' ') for s in (x['id'], x['scene'], x['fault'], x['owner'], x['state'] + (': ' + x['note'] if x['note'] else ''))) + ' |')
    open(D + '/LIST.md', 'w').write('\n'.join(o) + '\n'); print(len(l), 'faults')
