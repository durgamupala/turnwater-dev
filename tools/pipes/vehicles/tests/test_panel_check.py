"""Planted-fault tests for panel_check.py (the packing gate for opening panels): a packed glb is faked as its JSON
chunk alone (all the gate reads), each test breaks one panel the way packing could, and the gate must name it. The
first six faults all passed the gate before 12 Dec (it only asked for a node and a tw_hinge with two keys).

  python -m unittest discover -s tools/pipes/vehicles/tests -p 'test_*.py'      (plain python, no bpy needed)
"""
import copy, json, os, struct, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL_CHECK = os.path.join(os.path.dirname(HERE), 'panel_check.py')
sys.path.insert(0, os.path.dirname(HERE))
from panel_check import check  # noqa: E402

MOVERS = [   # as craft.py writes movers.json: a hinged front door, a tailgate, a sliding side door
  {'name': 'door_front_left', 'node': 'mv_door_front_left', 'kind': 'door', 'pivot': [0.9, 0.86, 0.6], 'axis': [0, 0, 1], 'open_deg': 68.0, 'rest': 'shut', 'slide': None},
  {'name': 'tailgate', 'node': 'mv_tailgate', 'kind': 'door', 'pivot': [-1.9, 0, 1.4], 'axis': [0, 1, 0], 'open_deg': -80.0, 'rest': 'shut', 'slide': None},
  {'name': 'side_slider', 'node': 'mv_side_slider', 'kind': 'door', 'pivot': [0, -0.9, 0.8], 'axis': [0, 0, 1], 'open_deg': 0.0, 'rest': 'shut', 'slide': [-0.7, 0, 0]},
]


def packed():
  """the glb JSON for MOVERS as fit_vehicle.py packs them: one LOD0 node per panel with a mesh and tw_hinge"""
  j = {'asset': {'version': '2.0'}, 'nodes': [{'name': 'van_LOD0', 'mesh': 0}], 'meshes': [{'primitives': [{'attributes': {'POSITION': 0}}]}],
       'accessors': [{'count': 4800, 'type': 'VEC3', 'componentType': 5126}]}
  for m in MOVERS:
    k = len(j['meshes']); j['meshes'].append({'primitives': [{'attributes': {'POSITION': len(j['accessors'])}}]}); j['accessors'].append({'count': 320, 'type': 'VEC3', 'componentType': 5126})
    ax = m['axis']; sl = m['slide']
    h = {'panel': m['name'], 'axis_blender': ax, 'axis_gltf': [ax[0], ax[2], -ax[1]], 'open_deg': m['open_deg'], 'rest': m['rest'], 'slide_gltf': [sl[0], sl[2], -sl[1]] if sl else None}
    j['nodes'].append({'name': 'van_mv_%s_LOD0' % m['name'], 'mesh': k, 'extras': {'tw_hinge': json.dumps(h)}})
  return j


def node(j, name): return next(nd for nd in j['nodes'] if nd['name'] == 'van_mv_%s_LOD0' % name)
def hinge(j, name): return json.loads(node(j, name)['extras']['tw_hinge'])
def set_hinge(j, name, **kw): h = hinge(j, name); h.update(kw); node(j, name)['extras']['tw_hinge'] = json.dumps(h)


class PanelCheck(unittest.TestCase):

  def issues(self, j, movers=MOVERS): return check(copy.deepcopy(movers), j)

  def assertCaught(self, j, *words):
    iss = self.issues(j); self.assertTrue(iss, 'the fault passed the panel gate')
    self.assertTrue(any(all(w in i for w in words) for i in iss), 'no issue names %s: %s' % (words, iss))

  def test_clean_pack_passes(self):
    self.assertEqual(self.issues(packed()), [])

  def test_empty_mesh(self):   # packing kept the node but dropped its triangles: an invisible door
    j = packed(); j['accessors'][node(j, 'door_front_left')['mesh']]['count'] = 0
    self.assertCaught(j, 'door_front_left', 'no geometry')

  def test_node_without_mesh(self):
    j = packed(); del node(j, 'tailgate')['mesh']
    self.assertCaught(j, 'tailgate', 'no geometry')

  def test_open_deg_sign_lost(self):   # a sign lost on the way: the tailgate would swing down into the bumper
    j = packed(); set_hinge(j, 'tailgate', open_deg=80.0)
    self.assertCaught(j, 'tailgate', 'wrong way')

  def test_slide_lost(self):   # a sliding leaf packed without its track: the game would swing it on a hinge it doesn't have
    j = packed(); set_hinge(j, 'side_slider', slide_gltf=None)
    self.assertCaught(j, 'side_slider', 'slide is lost')

  def test_hinges_swapped(self):   # two panels' extras crossed in a join
    j = packed(); a, b = node(j, 'door_front_left'), node(j, 'tailgate'); a['extras'], b['extras'] = b['extras'], a['extras']
    self.assertCaught(j, 'door_front_left', 'carries the hinge of tailgate')

  def test_zero_axis(self):
    j = packed(); set_hinge(j, 'door_front_left', axis_gltf=[0, 0, 0])
    self.assertCaught(j, 'door_front_left', 'not a direction')

  def test_packed_twice(self):   # a stale copy from an earlier LOD pass
    j = packed(); j['nodes'].append(dict(copy.deepcopy(node(j, 'tailgate')), name='van_old_mv_tailgate_LOD0'))
    self.assertCaught(j, 'tailgate', 'packed 2 times')

  def test_rest_changed(self):   # an airstair built deployed, packed as shut: it would open from the wrong pose
    movers = copy.deepcopy(MOVERS); movers[1]['rest'] = 'open'; j = packed()
    iss = check(movers, j); self.assertTrue(any('tailgate rests shut in the glb, open as built' in i for i in iss), iss)

  def test_hinged_panel_given_a_slide(self):
    j = packed(); set_hinge(j, 'door_front_left', slide_gltf=[0.5, 0, 0])
    self.assertCaught(j, 'door_front_left', 'hinged but packed with a slide')

  def test_lost_node_still_caught(self):   # the gate's first rule (buildings 12 Dec)
    j = packed(); j['nodes'] = [nd for nd in j['nodes'] if 'tailgate' not in nd['name']]
    self.assertCaught(j, 'tailgate', 'lost in packing')

  def test_missing_hinge_still_caught(self):
    j = packed(); node(j, 'tailgate')['extras'] = {}
    self.assertCaught(j, 'tailgate', 'no tw_hinge')

  def test_command_line(self):   # the way invent/run.sh calls it: a real glb file, a report file
    d = tempfile.mkdtemp(); j = packed(); set_hinge(j, 'tailgate', open_deg=80.0)
    b = json.dumps(j).encode(); b += b' ' * (-len(b) % 4)
    with open(os.path.join(d, 'van.glb'), 'wb') as f: f.write(b'glTF' + struct.pack('<II', 2, 20 + len(b)) + struct.pack('<I', len(b)) + b'JSON' + b)
    with open(os.path.join(d, 'movers.json'), 'w') as f: json.dump(MOVERS, f)
    subprocess.run([sys.executable, PANEL_CHECK, os.path.join(d, 'movers.json'), os.path.join(d, 'van.glb'), os.path.join(d, 'panels.json')], check=True, capture_output=True)
    rep = json.load(open(os.path.join(d, 'panels.json')))
    self.assertEqual(rep['verdict'], 'FAIL'); self.assertEqual(rep['panels'], 3); self.assertIn('wrong way', rep['issues'][0])


if __name__ == '__main__':
  unittest.main()
