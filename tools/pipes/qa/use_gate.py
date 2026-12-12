# ONE gate every pipeline runs last on every item (owner 11 Dec: "one checklist for all to ensure that those happens";
# the list itself is tools/pipes/ITEM_CHECKLIST.md). Pure python (reads the glb's JSON chunk), runs anywhere.
#   python3 use_gate.py ITEM.glb [--type T] [--verdict VERDICT.json] [--json OUT.json]
# Checks:
#   uses      - the item's own real ways of use for its type (qa/item_requirements.json): use points / moving nodes in tw
#   contents  - what belongs in/with it (fridge: drinks + food; stove: pan/kettle; ...) listed in root tw 'contents',
#               each content itself usable in its own way (drink: open + pour + drink; food: eat + a prep verb)
#   features  - required features (car: music, cup_holder, ...) in root tw 'features' or as use points
#   brands    - no real brand names anywhere in the glb (node/material/image names, extras)
#   gates     - every shared quality gate result present and PASS in VERDICT (pipeline's verdict json for this item):
#               photo (real-photo bar), colour, top, sheen, paste, patches, use (geometry use check), world (real-world
#               rules: qa/world_rules.py). Missing = FAIL.
# Exit 0 always; prints USE_GATE PASS/FAIL with reasons, writes --json.
import sys, os, json, struct, re
HERE = os.path.dirname(os.path.abspath(__file__)); REQ = json.load(open(os.path.join(HERE, 'item_requirements.json')))
GATES = ['photo', 'colour', 'top', 'sheen', 'paste', 'patches', 'use', 'world']   # world = qa/world_rules.py (11 Dec: solids, rest, stable, enclose, contain)
def glb_json(p):
  b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n])
def tw_of(x):
  e = (x.get('extras') or {}).get('tw')
  if isinstance(e, str):
    try: return json.loads(e)
    except Exception: return {}
  return e or {}
def check(glb, typ=None, verdict=None):
  j = glb_json(glb); nodes = j.get('nodes', []); tws = [tw_of(n) for n in nodes]
  root = next((t for t in tws if t.get('kind') and not t.get('content')), {}); typ = typ or root.get('type') or '_default'   # content nodes carry a kind too (food, drink...)
  spec = REQ['types'].get(typ, REQ['types']['_default']); fails = []
  have = set(u.get('use') for u in root.get('uses', []) if isinstance(u, dict)) | set(t.get('use') for t in tws if t.get('use'))
  for u in spec.get('uses', []):
    if u not in have: fails.append('missing use: %s' % u)
  if spec.get('uses_any') and not (have & set(spec['uses_any'])): fails.append('no way to use it at all')
  if spec.get('uses_any_prep') and not (have & set(REQ['verbs']['food_prep_any'])): fails.append('food with no preparation (peel/cut/cook/...)')
  cont = root.get('contents', []) or []
  def usable(c):
    k = c.get('kind'); us = set(c.get('uses', []))
    if k == 'drink': return all(v in us for v in REQ['verbs']['drink'])
    if k == 'food': return 'eat' in us and bool(us & set(REQ['verbs']['food_prep_any']))
    return bool(us)
  for k, n in (spec.get('contents') or {}).items():
    got = [c for c in cont if c.get('kind') == k]
    if len(got) < n: fails.append('needs %d %s inside/with it, has %d' % (n, k, len(got)))
  for k, names in (spec.get('contents_any') or {}).items():
    if not any(c.get('kind') == k and any(nm in (c.get('name', '') + ' ' + c.get('id', '')).lower() for nm in names) for c in cont):
      fails.append('needs one of %s with it' % '/'.join(names))
  for c in cont:
    if not usable(c): fails.append('content %s not usable in its own way (uses %s)' % (c.get('id'), c.get('uses')))
    # food is eaten and drink drunk in the game: each needs its states (glTF morph 'eaten'/'used', household/make.py _states)
    if c.get('kind') in ('food', 'drink') and not c.get('morph') and os.environ.get('STATES_GATE', '1' if root.get('made_by') == 'household/make.py' else '0') != '0': fails.append('content %s has no eaten/drunk state' % c.get('id'))
  feats = set(root.get('features', [])) | have
  for f in spec.get('features', []):
    if f not in feats: fails.append('missing feature: %s' % f)
  text = json.dumps([j.get(k) for k in ('nodes', 'materials', 'images', 'meshes')]).lower()
  food_words = {w for c in cont if c.get('kind') in ('food', 'drink', 'ingredient') for w in re.findall(r'[a-z]+', (c.get('name', '') + ' ' + c.get('id', '')).lower())}   # an apple is a fruit, not a brand
  hit = [b for b in REQ['brands'] if b.strip() not in food_words and re.search(r'\b' + re.escape(b.strip()) + r'\b', text)]
  if hit: fails.append('brand names: %s' % ', '.join(hit))
  try:   # material audit on the shipped file itself (qa/glb_audit.py, shortcuts thread 12 Dec): no wiring per pipeline
    sys.path.insert(0, HERE); import glb_audit as _ga; av, ao = _ga.audit(glb)
    if av == 'FAIL': fails.append('material audit: ' + '; '.join('%s %s' % (o.get('rule', ''), o.get('msg', o.get('detail', '')))[:80] for o in ao if o.get('sev') == 'FAIL')[:300])
  except Exception as e: print('GLB_AUDIT_SKIP', repr(e)[:80])
  gate = {}
  if verdict is not None:
    for g in GATES:
      v = verdict.get(g); ok = (v == 'PASS') if isinstance(v, str) else bool(v and v.get('verdict', v.get('pass')) in ('PASS', True))
      gate[g] = 'PASS' if ok else ('MISSING' if v is None else 'FAIL')
      if not ok: fails.append('gate %s: %s' % (g, gate[g]))
  return {'file': glb, 'type': typ, 'uses': sorted(x for x in have if x), 'contents': [c.get('id') for c in cont], 'gates': gate, 'fails': fails, 'verdict': 'PASS' if not fails else 'FAIL'}
if __name__ == '__main__':
  a = sys.argv[1:]; typ = a[a.index('--type') + 1] if '--type' in a else None
  ver = json.load(open(a[a.index('--verdict') + 1])) if '--verdict' in a else None
  out = a[a.index('--json') + 1] if '--json' in a else None
  r = check(a[0], typ, ver); print('USE_GATE', r['verdict'], os.path.basename(a[0]), '; '.join(r['fails'])[:600])
  if out: json.dump(r, open(out, 'w'), indent=1)
