#!/usr/bin/env python3
"""Stage battlefield glbs in the local game for hall captures: copy to game/public/freeze and add prelaunch manifest
entries (local capture only; the supervisor hands files to the game).   python3 stage.py GAME_DIR OUTDIR id [id ...]"""
import sys, os, json, shutil
g, out, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
fz = os.path.join(g, 'public', 'freeze'); mp = os.path.join(fz, 'manifest.json')
for i in ids: shutil.copy(os.path.join(out, i + '.glb'), os.path.join(fz, i + '.glb'))
m = json.load(open(mp))
for i in ids:
  m['items'][i] = {'status': 'prelaunch', 'pipeline': 'props', 'src': 'pipes/props/battlefield', 'file': i + '.glb', 'note': 'town round battlefield (factory review capture)', 'source': 'factory worker capture'}
tmp = mp + '.tmp%d' % os.getpid(); json.dump(m, open(tmp, 'w'), indent=1); os.replace(tmp, mp)
print('STAGED', ids)
