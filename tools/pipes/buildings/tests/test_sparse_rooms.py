# Sparse rooms (15 Dec, batch 3 job 10): the era II main room, the era III shop and the era III kitchen were marked FIX
# for reading empty (shop: a counter and two era VI bookcases on 21 m2). Plan-level checks, no Blender needed:
#   - every slot is placed (plan 'unplaced' empty) for each building that uses those kits, seeds 1-5
#   - each of those rooms holds at least MIN_SMALL small household things (decor: bowls, ladle, tally sticks, herbs ...)
#     and the shop at least one store besides its counter
#   - no modern decor (book_stack, storage_jars: era VI; shelves: the household 'shelves' is an oak bookcase of
#     books and pantry jars) in those rooms
#   - things set ON a host sit inside the host's top, herbs hung in a row never share wall space
#   - each room stays walkable from its doors (plan.Plan._walk_share >= 0.6; building_gate 'reach' wants 0.5)
#   python3 -m unittest tools/pipes/buildings/tests/test_sparse_rooms.py -v
# The furnished check (items resting, no clashes) is qa/decor_rest.py on a furnish.py glb.
import os, sys, json, subprocess, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE)
SPEC = json.load(open(os.path.join(BLD, 'buildings.json')))
SEEDS = [int(s) for s in os.environ.get('TEST_SEEDS', '1,2,3,4,5').split(',')]
ROOMS = {('era2', 'main'), ('era3', 'shop'), ('era3', 'kitchen')}
# 15 Dec more rooms: the other sparse era II-IV rooms (stone house living room and beds, shophouse workshop, potter's room,
# village shop store, cottage sleep room) were 0.14-0.45 items/m2. They hold at least MIN_SMALL_MORE small things.
MORE = {('era3', 'living'), ('era3', 'bed'), ('era3', 'workshop'), ('era3', 'store'), ('era2', 'potter_room'), ('era2', 'sleep')}
ROOMS = ROOMS | MORE
DECOR = {'carved_bowl', 'carved_ladle', 'tally_sticks', 'bread_board', 'mortar_pestle', 'pottage_pot', 'clay_jug',
         'oil_lamp', 'herb_bunch', 'woven_basket', 'clay_store_pot', 'water_jar'}
MODERN = {'book_stack', 'storage_jars', 'shelves'}
MIN_SMALL = int(os.environ.get('MIN_SMALL', '5')); MIN_SMALL_MORE = int(os.environ.get('MIN_SMALL_MORE', '3'))
IDS = [b['id'] for b in SPEC['buildings'] if b.get('room_kit') in {k for k, _ in ROOMS}]
_plans = {}; _walk = {}
sys.path.insert(0, BLD); import plan as PL
def plan(bid, seed):
  if (bid, seed) not in _plans:
    r = subprocess.run([sys.executable, os.path.join(BLD, 'plan.py'), os.path.join(BLD, 'buildings.json'), bid, str(seed)],
                       capture_output=True, text=True, timeout=600)
    if r.returncode: raise AssertionError('plan %s %d failed:\n%s' % (bid, seed, r.stderr[-2000:]))
    _plans[bid, seed] = json.loads(r.stdout)
  return _plans[bid, seed]
def rooms(bid, seed):
  b = next(x for x in SPEC['buildings'] if x['id'] == bid); P = plan(bid, seed)
  for r in P['rooms']:
    if (b['room_kit'], r['type']) in ROOMS and r['type'] not in b.get('rooms', {}): yield r, [s for s in P['slots'] if s['room'] == r['id']], P

class SparseRoomsDressed(unittest.TestCase):
  def test_every_slot_placed(self):
    for b in IDS:
      for s in SEEDS:
        with self.subTest(building=b, seed=s): self.assertFalse(plan(b, s)['unplaced'], plan(b, s)['unplaced'])
  def test_rooms_hold_small_things(self):
    n = 0
    for b in IDS:
      for s in SEEDS:
        for r, sl, _ in rooms(b, s):
          n += 1
          with self.subTest(building=b, seed=s, room=r['type']):
            small = [x['kind'] for x in sl if x['kind'] in DECOR]
            need = MIN_SMALL_MORE if (next(x for x in SPEC['buildings'] if x['id'] == b)['room_kit'], r['type']) in MORE else MIN_SMALL
            self.assertGreaterEqual(len(small), need, '%s %s holds only %s' % (b, r['type'], [x['kind'] for x in sl]))
            if r['type'] == 'shop':
              self.assertGreaterEqual(len([x for x in sl if x['kind'] in ('amphora_rack', 'grain_bin', 'plank_chest')]), 1)
    self.assertGreater(n, 0, 'no sparse room found in any plan')
  def test_no_modern_decor(self):
    for b in IDS:
      for s in SEEDS:
        for r, sl, _ in rooms(b, s):
          with self.subTest(building=b, seed=s, room=r['type']):
            self.assertEqual([x['kind'] for x in sl if x['kind'] in MODERN], [])
  def test_things_on_a_host_sit_inside_its_top(self):
    for b in IDS:
      for s in SEEDS:
        for r, sl, _ in rooms(b, s):
          for x in sl:
            if not x.get('on'): continue
            x0, y0, x1, y1, _ = x['box']
            ok = any(h['kind'] == x['on'] and h['box'][0] - 0.03 <= x0 and x1 <= h['box'][2] + 0.03 and
                     h['box'][1] - 0.03 <= y0 and y1 <= h['box'][3] + 0.03 for h in sl)
            with self.subTest(building=b, seed=s, item=x['kind']): self.assertTrue(ok, '%s not inside a %s top' % (x['kind'], x['on']))
  def test_hung_herbs_never_share_wall(self):
    for b in IDS:
      for s in SEEDS:
        for r, sl, _ in rooms(b, s):
          hs = [x['box'] for x in sl if x['kind'] == 'herb_bunch']
          for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
              a, c = hs[i], hs[j]
              ov = min(a[2], c[2]) - max(a[0], c[0]) > 0.01 and min(a[3], c[3]) - max(a[1], c[1]) > 0.01
              with self.subTest(building=b, seed=s, pair=(i, j)): self.assertFalse(ov, 'two herb bunches hang in one place')

  def test_rooms_stay_walkable(self):
    for b in IDS:
      for s in SEEDS:
        P = PL.Plan(PL.load(os.path.join(BLD, 'buildings.json'), b), s); p = P.solve()
        for r, sl, _ in rooms(b, s):
          rr = next(x for x in P.rooms if x['id'] == r['id'])
          with self.subTest(building=b, seed=s, room=r['type']):
            self.assertGreaterEqual(P._walk_share(rr, [x for x in p['slots'] if x['room'] == r['id']]), 0.6)

if __name__ == '__main__':
  unittest.main()
