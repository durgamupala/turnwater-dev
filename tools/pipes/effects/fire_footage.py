# Real filmed fire for game flipbooks (20 Dec). Our solver flames read as CGI to the photo bar on every hearth, framing
# and render setting (campfire z -3.6 to -5, needs -2.5), and top games ship fire as FILMED flames keyed into flipbooks.
# This finds Commons videos of fire on a dark background whose licence lets us SHIP them (CC0 / public domain only, so
# no attribution or share-alike strings attach to the game), downloads the original file, and cuts a few seconds of
# full-resolution frames + a licence manifest. Runs on a pod (Commons rate-limits the dev container).
#   python3 fire_footage.py OUT [max_clips]
# OUT/manifest.json: [{title, page, licence, artist, w, h, dur, dark_share, frames: 'OUT/<n>/NNNN.jpg' (2.6 s at 25 fps, <= 720p)}]
# Choosing and keying happens on CPU afterwards (fire_key.py): this only gathers candidates.
import json, os, sys, subprocess, urllib.parse, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ref_footage as RF
OUT = sys.argv[1]; MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 10; os.makedirs(OUT, exist_ok=True)
QUERIES = ['fire black background', 'flames black background', 'fire on black', 'campfire night', 'bonfire night',
           'campfire', 'burning wood fire', 'fire flames close up', 'wood fire night', 'fireplace flames', 'log fire']
OK_LIC = ('cc0', 'public domain', 'pd-', 'pdm')

def meta(titles):
  u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'prop': 'imageinfo',
      'iiprop': 'url|size|extmetadata', 'titles': '|'.join(titles)})
  d = json.loads(RF.get(u)); out = {}
  for p in d.get('query', {}).get('pages', {}).values():
    ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
    lic = (em.get('LicenseShortName', {}).get('value') or '') + ' ' + (em.get('License', {}).get('value') or '')
    art = re.sub('<[^>]+>', '', em.get('Artist', {}).get('value') or '')[:120]
    out[p['title']] = {'licence': lic.strip(), 'artist': art, 'url': ii.get('url'), 'w': ii.get('width', 0), 'h': ii.get('height', 0),
                       'dur': ii.get('duration', 0), 'page': ii.get('descriptionurl'), 'size': ii.get('size', 0)}
  return out

def dark_share(vid):
  # share of near-black pixels in a mid frame: fire on a dark background keys cleanly, fire in a sunlit forest doesn't
  r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '2', '-i', vid, '-frames:v', '1', '-vf', 'scale=160:-2,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
  b = r.stdout
  return sum(1 for x in b if x < 40) / max(1, len(b))

seen = {}; cands = []
for q in QUERIES:
  for v in RF.search(q, 40):
    if v['title'] not in seen: seen[v['title']] = v
titles = list(seen)
M = {}
for i in range(0, len(titles), 40):
  try: M.update(meta(titles[i:i + 40]))
  except Exception as e: print('META_FAIL', e, flush=True)
for t, m in M.items():
  lic = m['licence'].lower()
  if not any(k in lic for k in OK_LIC): continue
  if min(m['w'], m['h']) < 480: continue
  cands.append(dict(m, title=t))
print('FOOTAGE_CANDIDATES', len(titles), 'searched,', len(cands), 'CC0/PD >= 480p', flush=True)
cands.sort(key=lambda m: -m['h'])
man = []
for m in cands:
  if len(man) >= MAX: break
  vid = os.path.join(RF.CACHE, 'orig_' + str(abs(hash(m['url'])))[:14] + '.vid')
  try:
    if not os.path.exists(vid): open(vid, 'wb').write(RF.get(m['url']))
  except Exception as e: print('  skip', m['title'][:60], e, flush=True); continue
  ds = dark_share(vid)
  n = len(man); od = os.path.join(OUT, '%02d' % n); os.makedirs(od, exist_ok=True)
  st = max(0.0, min(5.0, (m['dur'] or 10) / 3))
  subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(st), '-t', '2.6', '-i', vid, '-vf', 'fps=25,scale=-2:min(720\\,ih)', '-q:v', '2', os.path.join(od, '%04d.jpg')])
  # small preview for the eye check, pushed with the results
  subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(st + 1), '-i', vid, '-frames:v', '1', '-vf', 'scale=-2:240', os.path.join(OUT, '%02d_preview.jpg' % n)])
  man.append({k: m[k] for k in ('title', 'page', 'licence', 'artist', 'w', 'h', 'dur')} | {'dark_share': round(ds, 3), 'dir': '%02d' % n})
  print('FOOTAGE', n, m['title'][:70], m['licence'][:30], '%dx%d' % (m['w'], m['h']), 'dark %.2f' % ds, flush=True)
json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1, ensure_ascii=False)
print('FOOTAGE_DONE', len(man), flush=True)
