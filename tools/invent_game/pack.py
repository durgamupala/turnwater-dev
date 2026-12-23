#!/usr/bin/env python3
"""New inventions into the game, with no hand work: reads what the World Clock wrote and gives the game a small model and
a card for each invention it does not have yet.
   python3 pack.py WORLD.json OUT_DIR --pipes DIR --python BPY_PYTHON [--stuff open_invention.json] [--only NAME] [--retry] [--jobs 4]
WORLD.json  a world.json of the clock (or any file with the same 'open' part: a forecast, a test copy)
OUT_DIR     what the game reads: index.json + one .glb per invention. Run it again every day: only new ones are built
--pipes     a checkout of the asset branch that holds tools/pipes (invent/assembly.py builds and checks every design)
--python    a Python with Blender's bpy in it (no graphics card needed)
An invention goes into the game only if its build passes assembly.py's own checks (every joint reaches, nothing floats,
wheels turn freely) and every stuff and ability in it is known. The rest are listed in refused.json with the reason."""
import argparse, concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(HERE, '..', '..', 'game')
MAP = json.load(open(os.path.join(HERE, 'ability_map.json'))); AB, ORDER = MAP['abilities'], MAP['order']
ALONG = {'edge_mohs', 'dry_store', 'sealed', 'boil', 'kiln', 'mould', 'heat_W', 'sun_fire', 'W_per_kg', 'fly_W_per_kg', 'carry_kg'}   # these only come along with another ability
STUFF = json.load(open(os.path.join(GAME, 'public', 'invent', 'stuff.json')))['stuff']
MAX_TRIS, MAX_KB, SECONDS = 60000, 700, 90
SAFE = re.compile(r'^[a-z][a-z0-9_]{1,60}$')


def find(world):
  for pl in world['open']['places']:
    for w in pl['works']: yield pl, w


def card(pl, w):
  """What the game needs to know, all of it from the engine's own words and numbers. Returns (card, reasons to refuse)."""
  f = w['assembly']['fit']['assembly']; can = {k: v for k, v in f['function'].items() if k != 'kind' and v}; why = []
  main = [k for k in can if k not in ALONG]; why += ['no use known for ability: ' + k for k in main if k not in AB]
  lead = w.get('for') if w.get('for') in AB and w.get('for') in can else next((k for k in ORDER if k in main), None)
  if lead is None: why.append('it does nothing the game knows')
  why += sorted({'no look for stuff: ' + s for s in {p['material'] for p in f['parts']} | {j.get('material') for j in f['joints'] if j.get('material')} if s not in STUFF})
  a = AB.get(lead, {}); idn = w['assembly']['id']
  if not SAFE.match(idn): why.append('bad id')
  if w['name'].lower() in REAL_NAMES: why.append('its name is a real name in our world')
  return {'id': idn, 'name': w['name'], 'place': pl['id'], 'day': w['day'], 'ability': lead, 'group': a.get('group'), 'use': a.get('use'),
          'does': w['does'], 'why': w['theory']['principles'][0]['plain'] if w.get('theory', {}).get('principles') else w['assembly'].get('theory', {}).get('principle', ''), 'can': can, 'kg': w['assembly']['fit']['mass_kg']}, why


# invented words that turned out to be, or to contain, a real language, people or place name (found by the World Clock's name check, 23 Dec 2026).
# They stay in the world's saved history but are never shown to a player.
REAL_NAMES = set('hutuso bedu bipi bunu dari defi dili havu hote kami koko nago nalu nuba roba tela temi'.split())
METALS = {'copper', 'tin', 'iron', 'bronze', 'steel'}


def wet(path):
  """A current cell works only with its metals IN the salt water, but the engine lists parts one above another and the
  builder stands the vessel on top of them. When they fit, they are stood on the vessel's floor, still joined to each other
  as designed. Nothing is added, removed or resized; only the binding from vessel to metal goes, since they now rest there."""
  spec = json.load(open(path)); f = spec['fit']['assembly']; pot = next((p for p in f['parts'] if p['shape'] == 'bowl'), None)
  if not f['function'].get('volts') or not pot: return
  inn = [p for p in f['parts'] if p is not pot]; solid = [p for p in inn if p['shape'] != 'cord']
  if len({p['material'] for p in solid} & METALS) < 2 or any(p['shape'] not in ('block', 'plank', 'plate', 'sheet', 'rod', 'cord') for p in inn): return
  lo, hi = [1e9] * 3, [-1e9] * 3
  for p in solid:
    pts = [[p['c'][i] + s * p['size'][i] / 2 for i in range(3)] for s in (-1, 1)] if 'size' in p else [[q[i] + s * p['r'] for i in range(3)] for q in (p['p0'], p['p1']) for s in (-1, 1)]
    for q in pts:
      for i in range(3): lo[i] = min(lo[i], q[i]); hi[i] = max(hi[i], q[i])
  w = pot.get('wall', 0.01); r = pot['r'] - w
  if ((hi[0] - lo[0]) ** 2 + (hi[1] - lo[1]) ** 2) ** 0.5 / 2 > r * 0.95: return
  d = [pot['c'][0] - (lo[0] + hi[0]) / 2, pot['c'][1] - (lo[1] + hi[1]) / 2, pot['c'][2] + w - 0.0005 - lo[2]]; mv = lambda q: [q[i] + d[i] for i in range(3)]
  for p in inn:
    for k in ('c', 'p0', 'p1'):
      if k in p: p[k] = mv(p[k])
    if 'pts' in p: p['pts'] = [mv(q) for q in p['pts']]
  f['joints'] = [dict(j, at=mv(j['at'])) for j in f['joints'] if pot['id'] not in (j['a'], j['b'])]; json.dump(spec, open(path, 'w'))


def build(spec, a, tmp):
  idn = os.path.basename(spec)[:-5]; out = os.path.join(tmp, idn)
  wet(spec)
  env = dict(os.environ, INVENT_GAME_OUT=out, CRAFT_PLANT=os.path.join(HERE, 'export_hook.py'))
  try: r = subprocess.run([a.python, os.path.join(a.pipes, 'tools/pipes/invent/craft.py'), '--', spec, os.path.join(GAME, 'public/tex/pbr'), out + '_unused.glb', '1', '512'], env=env, capture_output=True, text=True, timeout=SECONDS)
  except subprocess.TimeoutExpired: return idn, None, 'the build took longer than %d s' % SECONDS
  if not os.path.exists(out + '.json'): return idn, None, 'the build stopped: ' + (r.stderr.strip().splitlines() or ['no reason given'])[-1][:160]
  j = json.load(open(out + '.json'))
  if j['verdict'] != 'PASS': return idn, None, 'the build does not hold together: ' + '; '.join(j['issues'][:3])
  if j['tris'] > MAX_TRIS: return idn, None, 'too heavy for a phone: %d triangles' % j['tris']
  s = subprocess.run(['node', os.path.join(HERE, 'slim.mjs'), out + '.glb', out + '_s.glb'], capture_output=True, text=True)
  if s.returncode: return idn, None, 'could not be packed: ' + s.stderr.strip()[-160:]
  kb = os.path.getsize(out + '_s.glb') / 1000
  if kb > MAX_KB: return idn, None, 'too heavy for a phone: %d KB' % kb
  return idn, dict(j, kb=round(kb, 1), model=out + '_s.glb'), None


def main():
  p = argparse.ArgumentParser(); p.add_argument('world'); p.add_argument('out'); p.add_argument('--pipes', required=True); p.add_argument('--python', default=sys.executable)
  p.add_argument('--stuff'); p.add_argument('--only'); p.add_argument('--retry', action='store_true'); p.add_argument('--jobs', type=int, default=4); a = p.parse_args()
  a.pipes = os.path.abspath(a.pipes); os.makedirs(a.out, exist_ok=True); ip = os.path.join(a.out, 'index.json')
  idx = json.load(open(ip)) if os.path.exists(ip) else {'version': 1, 'day': 0, 'inventions': []}
  idx['inventions'] = [c for c in idx['inventions'] if c['name'].lower() not in REAL_NAMES]   # a word added to the list takes the thing off the shelf
  rp = os.path.join(a.out, 'refused.json'); before = {(r['id'], r['day']): r for r in (json.load(open(rp)) if os.path.exists(rp) and not a.retry else [])}   # a design that failed once fails again: --retry after the builder changes
  have = {(c['id'], c['day']) for c in idx['inventions']}; world = json.load(open(a.world)); todo, refused = {}, []
  for pl, w in find(world):
    if a.only and w['name'] != a.only: continue
    try: c, why = card(pl, w)
    except (KeyError, IndexError, TypeError) as e: refused.append({'id': '%s_%s' % (pl.get('id'), w.get('name')), 'day': w.get('day'), 'why': ['its record is incomplete: %r' % e]}); continue
    if (c['id'], c['day']) in have: continue
    if (c['id'], c['day']) in before: refused.append(before[(c['id'], c['day'])]); continue
    if why: refused.append({'id': c['id'], 'day': c['day'], 'why': why}); continue
    todo[c['id']] = (c, w['assembly'])
  with tempfile.TemporaryDirectory() as tmp:
    json.dump([x for _, x in todo.values()], open(os.path.join(tmp, 'new.json'), 'w')); sp = os.path.join(tmp, 'specs')
    subprocess.run([sys.executable, os.path.join(a.pipes, 'tools/pipes/invent/asm/from_world.py'), os.path.join(tmp, 'new.json'), sp, '100000'] + ([a.stuff] if a.stuff else []), check=True, stdout=subprocess.DEVNULL)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
      for idn, j, why in ex.map(lambda i: build(os.path.join(sp, i + '.json'), a, tmp), sorted(todo)):
        c = todo[idn][0]
        if why: refused.append({'id': idn, 'day': c['day'], 'why': [why]}); continue
        f = '%s_%d.glb' % (idn, c['day']); shutil.copyfile(j['model'], os.path.join(a.out, f))
        c.update(file=f, kb=j['kb'], tris=j['tris'], stuffs=j['stuffs'], box=j['box'], parts=j['parts'], turns=j['turns'], ground=j['ground'])
        idx['inventions'] = [o for o in idx['inventions'] if o['id'] != idn] + [c]
  idx['day'] = max([idx['day'], world['open'].get('day', 0)]); idx['inventions'].sort(key=lambda c: (c['day'], c['id']))
  used = {c['file'] for c in idx['inventions']}
  t = ip + '.new'; json.dump(idx, open(t, 'w'), separators=(',', ':')); os.replace(t, ip)   # the game never sees half a list
  for f in os.listdir(a.out):
    if f.endswith('.glb') and f not in used: os.remove(os.path.join(a.out, f))
  json.dump(refused, open(rp, 'w'), indent=1)
  print('%d new in the game, %d refused, %d in all, world day %d' % (sum((c['id'] in todo) for c in idx['inventions']), len(refused), len(idx['inventions']), idx['day']))
  for r in refused: print('  refused', r['id'], '-', '; '.join(r['why']))


if __name__ == '__main__': main()
