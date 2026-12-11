"""Owner listening page: one self-contained HTML (audio embedded) with, per PASSING cue, our sound next to two real
recordings of the same thing (held-out judges), what it is for, its route, licence and the gate numbers. Failing cues
are listed by name with the reason only (no audio), so nothing unfinished is presented as done.
python listen.py cues.json EXPORT_DIR REFS_DIR OUT.html"""
import json, os, sys, base64, glob, html
cues = json.load(open(sys.argv[1]))['cues']; E, R, OUT = sys.argv[2], sys.argv[3], sys.argv[4]
man = json.load(open(E + '/manifest.json'))['cues']; refs = json.load(open(R + '/refs.json'))['cues']
G = json.load(open(E + '/../gates.json')) if os.path.exists(E + '/../gates.json') else {}
C = json.load(open(E + '/../clap.json')) if os.path.exists(E + '/../clap.json') else {}
def aud(p): return '<audio controls preload="none" src="data:audio/ogg;base64,%s"></audio>' % base64.b64encode(open(p, 'rb').read()).decode()
rows, fails = [], []
for c in cues:
  m = man.get(c['id'])
  if not m: continue
  if not m['pass']:
    why = (G.get(c['id'], {}).get('technical', []) + G.get(c['id'], {}).get('real', []) + C.get(c['id'], {}).get('fails', []))[:1]
    fails.append('<li><b>%s</b>: %s</li>' % (c['id'], html.escape(why[0] if why else 'not passing'))); continue
  ours = ''.join(aud(E + '/' + f) for f in m['files'][:2])
  rr = [r for r in refs.get(c['id'], {}).get('refs', []) if os.path.exists(R + '/' + r['file'])][:2]
  real = ''.join('%s<div class="t">%s, %s</div>' % (aud(R + '/' + r['file']), html.escape((r.get('title') or '')[:50]), r['licence']) for r in rr)
  cl = C.get(c['id'], {})
  rows.append('<section><h2>%s</h2><p class="d">%s. For: %s. Route: %s.</p><div class="g"><div><h3>Ours</h3>%s</div><div><h3>Real recordings</h3>%s</div></div>'
              '<p class="n">Sounds-like score %.2f (real recordings %.2f and up); realness %.2f vs real %.2f.</p></section>' % (
              c['id'].replace('_', ' '), html.escape(c['prompt']), html.escape('; '.join(c.get('items', [])[:2])), m.get('source', ''), ours, real,
              cl.get('prompt') or 0, cl.get('real_prompt_p10') or 0, cl.get('realness') or 0, cl.get('real_realness') or 0))
page = '''<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Turnwater sounds: ours vs real</title>
<style>body{font:16px/1.45 system-ui,sans-serif;margin:0;padding:16px;background:#111;color:#eee;max-width:900px}h1{font-size:22px}h2{font-size:18px;margin:0 0 4px;text-transform:capitalize}
section{background:#1c1c1c;border-radius:10px;padding:12px;margin:12px 0}.g{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:600px){.g{grid-template-columns:1fr}}
h3{font-size:13px;color:#aaa;margin:6px 0}audio{width:100%%;margin:4px 0}.t,.n,.d{font-size:13px;color:#aaa}</style></head><body>
<h1>Turnwater sounds that passed: ours beside real recordings</h1><p class="d">Every sound here passed loudness, seam, spectrum-vs-real and "sounds like / reads as real" checks against real recordings it was not made from.</p>
%s<h2>Not passing yet (not shown)</h2><ul class="d">%s</ul></body></html>''' % (''.join(rows), ''.join(fails))
open(OUT, 'w').write(page); print(len(rows), 'passing,', len(fails), 'not passing')
