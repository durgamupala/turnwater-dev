#!/usr/bin/env python3
"""Planted-fault tests for use_gate 'modelled' (contents must be modelled, not just labelled; Duet job 32, 12 Dec).
Builds tiny glbs in pure python (no Blender), each with a pot whose grain is modelled, missing, empty or a speck.
Every fault must FAIL with 'only a label'; every clean twin must PASS. Stdlib only.
  python3 tools/pipes/qa/tests/contents_faults.py      exit 1 if any planted fault is missed or a clean case is flagged"""
import os, sys, json, struct, tempfile, shutil, io, contextlib
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, Q)
import use_gate, tw_meta
T = tempfile.mkdtemp(prefix='contf_')
GRAIN = {'id': 'grain', 'kind': 'food', 'name': 'wild grain', 'uses': ['eat', 'cook']}
ROOT = {'kind': 'item', 'type': 'pot', 'uses': [{'use': 'hold'}, {'use': 'pour'}, {'use': 'store'}]}

def glb(path, root_tw, contents=(), drop_root_contents=False):
  """root mesh (a 30 cm box) + per content: (id, size_m or None for an empty node, tris)"""
  pos = []; idx = []; acc = []; bv = []; meshes = []
  def box(s, tris):
    b = len(pos) // 3; h = s / 2
    for x in (-h, h):
      for y in (-h, h):
        for z in (0, s): pos.extend((x, y, z))
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)][:tris]
    i0 = len(idx); idx.extend(b + k for t in f for k in t)
    acc.append({'bufferView': 0, 'byteOffset': b * 12, 'componentType': 5126, 'count': 8, 'type': 'VEC3', 'min': [-h, -h, 0], 'max': [h, h, s]})
    acc.append({'bufferView': 1, 'byteOffset': i0 * 4, 'componentType': 5125, 'count': len(f) * 3, 'type': 'SCALAR'})
    meshes.append({'primitives': [{'attributes': {'POSITION': len(acc) - 2}, 'indices': len(acc) - 1}]}); return len(meshes) - 1
  nodes = [{'name': 'pot_LOD0', 'mesh': box(0.3, 12), 'children': []}]; clist = []
  for cid, size, tris in contents:
    n = {'name': 'pot_c_' + cid, 'extras': {'tw': json.dumps(dict(GRAIN, content=True, id=cid))}, 'children': []}
    nodes.append(n); nodes[0]['children'].append(len(nodes) - 1)
    if size is not None:
      nodes.append({'name': 'pot_c_%s_m0' % cid, 'mesh': box(size, tris)}); n['children'].append(len(nodes) - 1)
    clist.append(dict(GRAIN, id=cid, node=n['name']))
  rt = dict(root_tw);
  if clist and not drop_root_contents: rt['contents'] = clist
  nodes[0]['extras'] = {'tw': json.dumps(rt)}
  pb = struct.pack('<%df' % len(pos), *pos); ib = struct.pack('<%dI' % len(idx), *idx)
  j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes, 'meshes': meshes, 'accessors': acc,
       'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(pb)}, {'buffer': 0, 'byteOffset': len(pb), 'byteLength': len(ib)}],
       'buffers': [{'byteLength': len(pb) + len(ib)}]}
  js = json.dumps(j).encode(); js += b' ' * (-len(js) % 4); bn = pb + ib; bn += b'\0' * (-len(bn) % 4)
  with open(path, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bn)))
    f.write(struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bn), 0x004E4942) + bn)
  return path

def gate(p, typ='pot', env=None):
  old = os.environ.get('USE_GATE_MODELLED')
  if env: os.environ['USE_GATE_MODELLED'] = env
  try:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): r = use_gate.check(p, typ)
    return r, buf.getvalue()
  finally:
    if env: os.environ.pop('USE_GATE_MODELLED') if old is None else os.environ.__setitem__('USE_GATE_MODELLED', old)

def label_only_via_tw_meta():   # the real regression: a recipe that stops modelling, props.json still lists the grain
  p = glb(os.path.join(T, 'tw_meta.glb'), ROOT); tw_meta.write(p, {'type': 'pot', 'uses': ['hold', 'pour', 'store'], 'contents': [GRAIN]}); return p

cases = [  # (name, glb path, type, env, expect FAIL?, expect WARN?)
  ('clean: grain modelled (12 tris, 20 cm)', glb(os.path.join(T, 'ok.glb'), ROOT, [('grain', 0.2, 12)]), 'pot', None, False, False),
  ('fault: grain only a label (no node)', glb(os.path.join(T, 'label.glb'), dict(ROOT, contents=[GRAIN])), 'pot', None, True, False),
  ('fault: label written by tw_meta from props.json', label_only_via_tw_meta(), 'pot', None, True, False),
  ('fault: content node with no mesh under it', glb(os.path.join(T, 'empty.glb'), ROOT, [('grain', None, 0)]), 'pot', None, True, False),
  ('fault: content node with a 1 mm speck', glb(os.path.join(T, 'speck.glb'), ROOT, [('grain', 0.001, 12)]), 'pot', None, True, False),
  ('fault: content node with 0 triangles', glb(os.path.join(T, 'notri.glb'), ROOT, [('grain', 0.2, 0)]), 'pot', None, True, False),
  ('clean: 6 mm kernel heap is real geometry', glb(os.path.join(T, 'small.glb'), ROOT, [('grain', 0.006, 12)]), 'pot', None, False, False),
  ('clean: other type, label only -> WARN, not FAIL', glb(os.path.join(T, 'other.glb'), dict(ROOT, type='lander', contents=[dict(GRAIN, kind='tool', uses=['hold'])])), 'lander', None, False, True),
  ('fault: other type, label only, USE_GATE_MODELLED=all', os.path.join(T, 'other.glb'), 'lander', 'all', True, False),
]
bad = 0
for name, p, typ, env, want_fail, want_warn in cases:
  r, out = gate(p, typ, env)
  lab = [f for f in r['fails'] if 'only a label' in f]; warn = 'USE_GATE_WARN' in out
  ok = (bool(lab) == want_fail) and (warn == want_warn) and (want_fail or r['verdict'] == 'PASS' or not lab)
  bad += not ok
  print('ok  ' if ok else 'MISS', name, '|', (lab[0] if lab else ('WARN' if warn else r['verdict'])))
# every real era I container the props pipeline builds must name its contents in the strict list
req = json.load(open(os.path.join(Q, 'item_requirements.json')))
props = json.load(open(os.path.join(Q, '..', 'props', 'props.json')))['props']
for p in props:
  if p.get('gen', '').startswith('assemble:') and p.get('contents') and p.get('type') in ('pot', 'basket', 'quern', 'water_skin'):
    ok = p['type'] in req.get('contents_modelled', []); bad += not ok
    print('ok  ' if ok else 'MISS', 'strict list holds', p['id'], p['type'])
shutil.rmtree(T, ignore_errors=True)
print('contents_faults:', 'PASS' if not bad else '%d MISSED' % bad); sys.exit(1 if bad else 0)
