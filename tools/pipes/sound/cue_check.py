"""Every sound an item asks for must exist and pass. Scans the pipelines' item declarations for sound cues
(vehicles/forms.py feat(..., 'sound', cue=...), fit_vehicle CUES, glb root/node extras tw.cue when given glbs) and
reports cues that have no sound, or whose sound has not passed its gates (manifest.json from export.py).
python cue_check.py MANIFEST.json [ITEM.glb ...]"""
import json, re, sys, os, glob
here = os.path.dirname(os.path.abspath(__file__)); pipes = os.path.dirname(here)
man = json.load(open(sys.argv[1]))['cues'] if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else {}
cues = {c['id'] for c in json.load(open(here + '/cues.json'))['cues']}
want = {}
for f in glob.glob(pipes + '/*/*.py'):
  for m in re.finditer(r"cue\s*=\s*'([a-z0-9_]+)'", open(f).read()): want.setdefault(m.group(1), set()).add(os.path.relpath(f, pipes))
fv = pipes + '/vehicles/fit_vehicle.py'
if os.path.exists(fv):
  m = re.search(r"CUES = \{([^}]*)\}", open(fv).read())
  for c in re.findall(r"'([a-z0-9_]+)'", m.group(1) if m else ''): want.setdefault(c, set()).add('vehicles/fit_vehicle.py CUES')
for g in sys.argv[2:]:
  import struct
  b = open(g, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L])
  for n in j.get('nodes', []) + [j.get('scenes', [{}])[0]]:
    tw = (n.get('extras') or {}).get('tw') or {}
    for f in tw.get('features', []) if isinstance(tw, dict) else []:
      if isinstance(f, dict) and f.get('cue'): want.setdefault(f['cue'], set()).add(os.path.basename(g))
bad = 0
for c, src in sorted(want.items()):
  st = 'NO SOUND' if c not in cues else ('not exported' if c not in man else ('PASS' if man[c]['pass'] else 'gates failing'))
  bad += st != 'PASS'; print('%-16s %-14s %s' % (c, st, ', '.join(sorted(src))))
print('%d cues asked for, %d not passing' % (len(want), bad)); sys.exit(1 if bad else 0)
