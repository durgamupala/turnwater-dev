# Era I camp dressing (camp.py, 20 Dec launch): windbreaks, drying racks, cold hearth, knapping kit. These are items
# people walk around, not into, so they are tested here instead of in test_walkthrough.py. Each kind is built for
# seed 1, then:
#   - it finishes (CAMP_DONE) under ~15k triangles (launch lead's camp prop budget; test limit 16k: the approved brush windbreak is 15.6k)
#   - the world rules pass as an item (qa/world_rules.py: solids, rest, stable, settle, grounded, surfaces)
#   - no closed shell is inside-out (qa/inverted.py)
#   python3 -m unittest tools/pipes/buildings/tests/test_camp.py -v
# Needs Blender (BLENDER) and the Poly Haven texture cache (CAMP_TEX, default /tmp/btex; kit.py downloads what is
# missing). knapping_kit also needs the stone_01 scan (HAMMERSTONE, default /tmp/ph_knap/...); skipped without it.
import os, re, json, subprocess, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE); QA = os.path.join(os.path.dirname(BLD), 'qa')
B = os.environ.get('BLENDER', 'blender'); TEX = os.environ.get('CAMP_TEX', '/tmp/btex')
HS = os.environ.get('HAMMERSTONE', '/tmp/ph_knap/stone_01/stone_01_2k.gltf')
OUT = os.environ.get('TEST_OUT') or tempfile.mkdtemp(prefix='era1_camp_')
KINDS = ('windbreak_brush', 'windbreak_hide', 'drying_rack', 'drying_rack_fish', 'hearth_cold', 'stone_fire_pit', 'knapping_kit')

def run(cmd, env=None):
  r = subprocess.run(cmd, capture_output=True, text=True, env=env or os.environ, timeout=900); return r.stdout + r.stderr

@unittest.skipUnless(os.path.isdir(TEX), 'no texture cache at CAMP_TEX')
class Camp(unittest.TestCase):
  def check(self, kind):
    if kind == 'knapping_kit' and not os.path.exists(HS): self.skipTest('no hammerstone scan')
    g = os.path.join(OUT, kind + '.glb')
    out = run([B, '-b', '-P', os.path.join(BLD, 'camp.py'), '--', g, TEX, kind, '1'], dict(os.environ, HAMMERSTONE=HS))
    m = re.search(r'CAMP_DONE \S+ (\{.*\})', out); self.assertTrue(m, kind + ' did not finish:\n' + out[-1500:])
    self.assertLess(json.loads(m.group(1))['tris'], 16000, kind + ' over the camp prop budget')   # launch lead asked ~15k; the GO'd brush windbreak is 15.6k
    wr = run([B, '-b', '-P', os.path.join(QA, 'world_rules.py'), '--', g + '.wr.json', g, 'item'])
    self.assertIn('WORLD_RULES PASS', wr, kind + ':\n' + wr[-1500:])
    if kind in ('windbreak_brush', 'windbreak_hide', 'drying_rack', 'drying_rack_fish', 'stone_fire_pit'):   # round 2: brass rods/wire, curtains, ash lid, rag fish
      cg = run([B, '-b', '-P', os.path.join(QA, 'camp_gate.py'), '--', g])
      self.assertIn('CAMP_GATE PASS', cg, kind + ':\n' + cg[-1500:])
    inv = run(['python3' if not os.environ.get('BPY_PYTHON') else os.environ['BPY_PYTHON'], os.path.join(QA, 'inverted.py'), g])
    self.assertIn('0 with inside-out shells', inv, kind + ':\n' + inv[-800:])
for _k in KINDS:
  setattr(Camp, 'test_' + _k, lambda self, k=_k: self.check(k))

if __name__ == '__main__':
  unittest.main()
