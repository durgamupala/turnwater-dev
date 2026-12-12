#!/usr/bin/env python3
"""Planted faults: do the household gates catch what they claim to? Takes clean built glbs, plants one known fault per
copy (glb JSON edits only, geometry buffers untouched), runs the gate that should catch it and expects FAIL/FIX; the
clean glb must PASS the same gate first (else the case says nothing).
  python3 planted_faults.py BUILT_DIR [BLENDER_PY]   (BUILT_DIR has fridge_bl.glb, counter_bl.glb, sink_unit_bl.glb,
  carved_bowl_bl.glb from make.py; BLENDER_PY runs use_check/world_rules, default /tmp/bpyenv/bin/python)
Exit 0 only if every planted fault is caught."""
import json, os, struct, subprocess, sys, tempfile, shutil
D = sys.argv[1]; BPY = sys.argv[2] if len(sys.argv) > 2 else '/tmp/bpyenv/bin/python'
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.join(H, '..', 'qa'); T = tempfile.mkdtemp(prefix='hhfault_')

def load(p):
  b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + jl]), b[20 + jl:]
def save(p, j, rest):
  js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
  open(p, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest)
def tw(n):
  t = (n.get('extras') or {}).get('tw'); return (json.loads(t) if isinstance(t, str) else t) or {}
def set_tw(n, t): n.setdefault('extras', {})['tw'] = json.dumps(t)
def root(j): return next(n for n in j['nodes'] if tw(n).get('kind') == 'household')

def run(gate, glb):
  if gate == 'use_gate': o = subprocess.run([sys.executable, os.path.join(Q, 'use_gate.py'), glb], capture_output=True, text=True).stdout; return 'USE_GATE PASS' in o, o
  if gate == 'sheen': o = subprocess.run([sys.executable, os.path.join(Q, 'colour_gate.py'), '--sheen', glb], capture_output=True, text=True).stdout; return 'SHEEN PASS' in o, o
  if gate == 'glb_audit': o = subprocess.run([sys.executable, os.path.join(Q, 'glb_audit.py'), glb], capture_output=True, text=True).stdout; return 'GLB_AUDIT PASS' in o, o
  if gate == 'use_check': o = subprocess.run([BPY, os.path.join(H, 'use_check.py'), '--', glb, glb + '.uc.json'], capture_output=True, text=True).stdout; return 'USE_CHECK PASS' in o, o
  if gate == 'world_rules':
    o = subprocess.run([BPY, os.path.join(Q, 'world_rules.py'), '--', glb + '.wr.json', glb, 'item'], capture_output=True, text=True, env=dict(os.environ, BLENDER_CMD=BPY)).stdout; return 'WORLD_RULES PASS' in o, o

# --- the faults
def no_states(j):   # a drink loses its drunk state (tw only): the game could never empty the mug
  r = root(j); t = tw(r); c = next(c for c in t['contents'] if c.get('kind') in ('drink', 'food')); c.pop('morph', None); c.pop('states', None); set_tw(r, t)
def no_contents(j):   # the fridge loses its stock: an empty fridge is not the item the owner asked for
  r = root(j); t = tw(r); t['contents'] = [c for c in t['contents'] if c.get('kind') not in ('drink', 'food')]; set_tw(r, t)
def no_uses(j):   # a sink that can't be switched on
  r = root(j); t = tw(r); t['uses'] = [u for u in t['uses'] if u.get('use') not in ('switch', 'water')]; set_tw(r, t)
  for n in j['nodes']:   # and the lever / water nodes themselves
    tt = tw(n)
    if tt.get('use') in ('switch', 'water') and n is not r: tt.pop('use'); set_tw(n, tt)
def float_content(j):   # an apple hovering 3 cm over the counter
  n = next(n for n in j['nodes'] if tw(n).get('content') and tw(n).get('kind') == 'food'); tr = n.setdefault('translation', [0, 0, 0]); tr[1] += 0.03   # glTF y up
def dry_sheen(j):   # oiled-wood plastic film: a dry material at the glTF default specular
  m = next(m for m in j['materials'] if 'wood' in m.get('name', '').lower()); m.setdefault('extensions', {})['KHR_materials_specular'] = {'specularFactor': 1.0}
def wet_wood(j):   # wet-look gloss on wood (white patches in sun)
  m = next(m for m in j['materials'] if 'wood' in m.get('name', '').lower()); m.setdefault('pbrMetallicRoughness', {})['roughnessFactor'] = 0.08
  m['pbrMetallicRoughness'].pop('metallicRoughnessTexture', None)
def twin_part(j):   # a carcass panel drawn twice in the same place: z-fight / black in Cycles
  i, n = next((i, n) for i, n in enumerate(j['nodes']) if 'mesh' in n and 'carc' in n.get('name', '') and n['name'].endswith('LOD0'))
  c = dict(n); c['name'] = n['name'].replace('_LOD0', 'x_LOD0'); c.pop('children', None); j['nodes'].append(c); k = len(j['nodes']) - 1
  par = next((p for p in j['nodes'] if i in p.get('children', [])), None)
  (par.setdefault('children', []) if par else j['scenes'][0]['nodes']).append(k)

CASES = [('drink without a drunk state', 'counter', no_states, 'use_gate'), ('fridge emptied of food and drink', 'fridge', no_contents, 'use_gate'),
         ('sink tap removed', 'sink_unit', no_uses, 'use_gate'), ('apple floating 3 cm', 'counter', float_content, 'use_check'),
         ('dry wood at full specular', 'carved_bowl', dry_sheen, 'sheen'), ('wet-gloss wood', 'carved_bowl', wet_wood, 'glb_audit'),
         ('carcass panel doubled', 'sink_unit', twin_part, 'world_rules')]
caught = 0; clean_ok = {}
for name, item, fault, gate in CASES:
  src = os.path.join(D, item + '_bl.glb')
  if (item, gate) not in clean_ok: clean_ok[(item, gate)] = run(gate, src)[0]
  if not clean_ok[(item, gate)]: print('PLANT SKIP %-34s clean %s already fails %s' % (name, item, gate)); continue
  j, rest = load(src); fault(j); dst = os.path.join(T, '%s_%s_bl.glb' % (item, fault.__name__)); save(dst, j, rest)
  ok, out = run(gate, dst); caught += not ok
  print('PLANT %s %-34s %s on %s' % ('CAUGHT' if not ok else 'MISSED', name, gate, item))
shutil.rmtree(T, ignore_errors=True)
print('PLANTED_FAULTS %d/%d caught' % (caught, len(CASES))); sys.exit(0 if caught == len(CASES) else 1)
