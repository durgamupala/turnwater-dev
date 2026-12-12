#!/usr/bin/env python3
"""Planted-fault tests for qa/rig_check.py (Duet building-tests pattern: plant each fault, the gate must go red).
Every real body in bodies/ must PASS; each planted fault, made in its own copy, must fail its own gate with a reason.
  python3 tools/pipes/humans/qa/tests/rig_faults.py [--body walker] [--legacy PYTHON_WITH_BPY|BLENDER] [--keep DIR]
--legacy also runs the gates param/mh_rig.py had before (qa/tests/legacy_gates.py, Blender) on each copy, to show
what they let through. Exit 1 if any fault is missed or a real body fails.
Faults are written straight into the glb's own data, as a broken exporter or hand edit would leave them (Blender's
exporter would normalise weights and rebuild bind matrices on the way out and hide half of them)."""
import os, shutil, subprocess, sys, tempfile, json
import numpy as np
T = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(T); HUM = os.path.dirname(Q)
sys.path.insert(0, Q)
import glbio as G, rig_check as RC
MOTION = os.path.join(HUM, 'motion', 'game_motion_fit.glb'); SKEL = os.path.join(HUM, '..', 'people', 'assets', 'skeleton.glb')

# ---------------------------------------------------------------- planting helpers (all on the glb's own data)
def worlds(g):
  par = g.parents(); W = {}
  def w(i):
    if i not in W: W[i] = (w(par[i]) @ G.trs(g.J['nodes'][i])) if i in par else G.trs(g.J['nodes'][i])
    return W[i]
  for i in range(len(g.J['nodes'])): w(i)
  return W
def set_local(g, i, M):
  n = g.J['nodes'][i]; n.pop('matrix', None); S = np.linalg.norm(M[:3, :3], axis=0)
  n['translation'] = [float(x) for x in M[:3, 3]]; n['rotation'] = [float(x) for x in G.m2q(M[:3, :3] / S)]; n['scale'] = [float(x) for x in S]
def skin_ibm(g):
  sk = g.J['skins'][0]; return sk, g.read(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
def rebind(g, W_old):
  """Keep the rest skin where it was after joints moved: IBM' = inv(W_new) W_old IBM."""
  sk, ibm = skin_ibm(g); Wn = worlds(g)
  for k, j in enumerate(sk['joints']): ibm[k] = np.linalg.inv(Wn[j]) @ W_old[j] @ ibm[k]
  g.write(sk['inverseBindMatrices'], ibm.transpose(0, 2, 1).reshape(len(ibm), 16))
def turn_rest(g, name, R):
  """Turn a joint's rest frame by R (in its own frame); children and the skin stay put."""
  W0 = worlds(g); i = g.find(name); L = G.trs(g.J['nodes'][i]); Ln = L.copy(); Ln[:3, :3] = L[:3, :3] @ R
  for c in g.J['nodes'][i].get('children', []): set_local(g, c, np.linalg.inv(Ln) @ L @ G.trs(g.J['nodes'][c]))
  set_local(g, i, Ln); rebind(g, W0)
def prims(g):
  return [p for p in g.J['meshes'][g.J['nodes'][[i for i, n in enumerate(g.J['nodes']) if 'skin' in n][0]]['mesh']]['primitives']]
def to_cm(g, node_scale):
  """Everything in centimetres; node_scale: put a 0.01 scale on the armature node (the FBX habit) so it LOOKS right."""
  sk, ibm = skin_ibm(g); S100 = np.diag([100, 100, 100, 1.0]); S001 = np.diag([0.01, 0.01, 0.01, 1.0])
  root = [i for i in range(len(g.J['nodes'])) if i not in g.parents()][0]
  for i, n in enumerate(g.J['nodes']):
    if 'translation' in n and not (node_scale and i == root): n['translation'] = [100 * x for x in n['translation']]
  if node_scale: g.J['nodes'][root]['scale'] = [0.01, 0.01, 0.01]
  for p in prims(g): a = p['attributes']['POSITION']; g.write(a, g.read(a) * 100)
  ibm = np.stack([S100 @ m @ S001 for m in ibm]); g.write(sk['inverseBindMatrices'], ibm.transpose(0, 2, 1).reshape(len(ibm), 16))
def weights_edit(g, fn):
  """fn(rig, P, J, W) -> new W for all vertices (prim order); written back raw (no normalising)."""
  r = G.Rig(g); W = fn(r, r.P, r.Jraw.copy(), r.Wraw.copy()); o = 0
  for p in prims(g):
    a = p['attributes']; n = g.J['accessors'][a['POSITION']]['count']; g.write(a['WEIGHTS_0'], W[o:o + n, :4]); o += n
def joints_edit(g, fn):
  r = G.Rig(g); J, W = fn(r, r.P, r.Jraw.copy(), r.Wraw.copy()); o = 0
  for p in prims(g):
    a = p['attributes']; n = g.J['accessors'][a['POSITION']]['count']; g.write(a['JOINTS_0'], J[o:o + n, :4]); g.write(a['WEIGHTS_0'], W[o:o + n, :4]); o += n
def flip_clip(m, clip, bone):
  """Reverse a joint's bend in one clip (a retarget sign error): q' = R0 q^-1 R0 about the game skeleton rest R0."""
  s = G.Glb(SKEL); R0 = G.q2m(s.J['nodes'][s.find(bone)].get('rotation', [0, 0, 0, 1])); N = m.names()
  a = next(x for x in m.J['animations'] if x['name'] == clip)
  for c in a['channels']:
    if N[c['target']['node']] == bone and c['target']['path'] == 'rotation':
      acc = a['samplers'][c['sampler']]['output']; q = m.read(acc).astype(np.float64)
      m.write(acc, np.array([G.m2q(R0 @ G.q2m(x / np.linalg.norm(x)).T @ R0) for x in q])); return
  raise KeyError(bone)

# ---------------------------------------------------------------- the faults
def f_roll(g): turn_rest(g, 'hand_r', G.axis_angle([0, 1, 0], 180))                     # hand roll flipped 180
def f_wsum(g):                                                                            # 5th+ influences dropped, not renormalised
  def fn(r, P, J, W):
    k = r.jn.index('lowerarm_l'); m = (J == k).any(1) & (W.max(1) < 0.95); W[m] *= 0.7; return W
  weights_edit(g, fn)
def f_stray(g):                                                                           # one inner-thigh vertex follows the right hand
  def fn(r, P, J, W):
    W0 = r.world(); th = W0[r.joints[r.jn.index('thigh_l')]][:3, 3]; ca = W0[r.joints[r.jn.index('calf_l')]][:3, 3]
    mid = (th + ca) / 2; v = int(np.argmin(np.linalg.norm(P - mid - np.array([-0.06, 0, 0]), axis=1)))
    k = int(np.argmin(W[v])); J[v, k] = r.jn.index('hand_r'); W[v] *= 0.5 / max(W[v].sum() - W[v, k], 1e-9); W[v, k] = 0.5; return J, W
  joints_edit(g, fn)
def f_ik(g): g.J['nodes'][g.find('foot_l')]['name'] = 'foot.L'                            # Blender-style name: foot IK target gone
def f_fist(g):                                                                            # knuckle pivots on the back of the hand
  W0 = worlds(g); up = RC.rot3(W0[g.find('hand_l')]).T @ np.array([0, 1.0, 0])         # 1.5 cm toward the back (palms down at rest)
  for f in ('index', 'middle', 'ring', 'pinky'):
    n = g.J['nodes'][g.find('%s_01_l' % f)]; n['translation'] = [float(x) for x in np.array(n['translation']) + 0.015 * up]
  rebind(g, W0)
def f_shoulder(g):                                                                        # shoulder joint 6 cm too high (people/rig.py's
  W0 = worlds(g); i = g.find('upperarm_l'); n = g.J['nodes'][i]                           # Quaternius shoulder height on a MakeHuman body)
  L = G.trs(n); L2 = L.copy(); L2[:3, 3] += np.linalg.inv(W0[g.parents()[i]])[:3, :3] @ np.array([0, 0.06, 0])
  for c in n.get('children', []): set_local(g, c, np.linalg.inv(L2) @ L @ G.trs(g.J['nodes'][c]))
  set_local(g, i, L2); rebind(g, W0)
def f_cm(g): to_cm(g, node_scale=False)
def f_cm_node(g): to_cm(g, node_scale=True)
def f_knee(m): flip_clip(m, 'Walk_Loop', 'calf_l')
def f_elbow(m): flip_clip(m, 'Sprint_Loop', 'lowerarm_r')

FAULTS = [  # (id, what, plant, on 'body' or 'motion', gate that must fail)
  ('roll_flip', 'hand_r rest roll flipped 180 deg', f_roll, 'body', 'roll'),
  ('knee_backward', 'Walk_Loop: left knee bends backward (retarget sign error)', f_knee, 'motion', 'hinge'),
  ('elbow_backward', 'Sprint_Loop: right elbow bends backward (retarget sign error)', f_elbow, 'motion', 'hinge'),
  ('weights_sum', 'left forearm weights sum to 0.7 (influences dropped, not renormalised)', f_wsum, 'body', 'weights'),
  ('stray_vertex', 'one inner left-thigh vertex weighted 0.5 to the right hand', f_stray, 'body', 'far'),
  ('missing_ik', 'foot_l exported as foot.L (foot IK target missing)', f_ik, 'body', 'bones'),
  ('fist_through', 'left knuckle pivots 1.5 cm toward the back of the hand: curled fingers go into the palm', f_fist, 'body', 'fist'),
  ('shoulder_collapse', 'left shoulder joint 6 cm too high: the shoulder caves in with the arm down, balloons with it up', f_shoulder, 'body', 'shoulder'),
  ('scale_cm', 'whole rig and mesh in centimetres', f_cm, 'body', 'units'),
  ('scale_cm_node', 'centimetre rig under a 0.01 armature node (looks right at rest)', f_cm_node, 'body', 'units'),
]

def legacy(py, body, motion):
  if not py: return None
  cmd = [py, '-b', '-P'] if os.path.basename(py).startswith('blender') else [py]
  out = subprocess.run(cmd + [os.path.join(T, 'legacy_gates.py'), '--', body, motion], capture_output=True, text=True).stdout
  ln = [l for l in out.splitlines() if l.startswith('LEGACY')]
  return ln[-1].split(' ', 2)[1:] if ln else ['ERROR', out[-300:]]

def main():
  a = sys.argv[1:]; body = 'walker'; py = None; keep = None
  if '--body' in a: body = a[a.index('--body') + 1]
  if '--legacy' in a: py = a[a.index('--legacy') + 1]
  if '--keep' in a: keep = a[a.index('--keep') + 1]; os.makedirs(keep, exist_ok=True)
  D = keep or tempfile.mkdtemp(); bad = 0; rows = []
  reals = sorted(f for f in os.listdir(os.path.join(HUM, 'bodies')) if f.endswith('.glb'))
  for f in reals:
    p = os.path.join(HUM, 'bodies', f); r = RC.run(p, MOTION, SKEL); ok = r['verdict'] == 'PASS'; bad += not ok
    lg = legacy(py, p, MOTION)
    print('ok  ' if ok else 'FAIL', 'real', f, r['verdict'], r['reasons'] or '', ('| before: %s' % lg[0]) if lg else '')
    rows.append({'case': f, 'kind': 'real', 'ok': ok, 'verdict': r['verdict'], 'reasons': r['reasons'], 'legacy': lg})
  src = os.path.join(HUM, 'bodies', '%s_base_bl.glb' % body)
  for fid, what, plant, on, gate in FAULTS:
    if on == 'body':
      g = G.Glb(src); plant(g); bp = os.path.join(D, '%s_%s.glb' % (body, fid)); g.save(bp); mp = MOTION
    else:
      m = G.Glb(MOTION); plant(m); mp = os.path.join(D, 'motion_%s.glb' % fid); m.save(mp); bp = src
    r = RC.run(bp, mp, SKEL); fails = [k for k, v in r['gates'].items() if not v]
    ok = gate in fails and bool(r['reasons'].get(gate)); bad += not ok
    lg = legacy(py, bp, mp)
    print('ok  ' if ok else 'MISS', fid, '->', gate, 'FAIL' if gate in fails else 'pass', '| all failing:', fails, ('| before: %s' % lg[0]) if lg else '')
    print('      ', r['reasons'].get(gate, '(no reason)'))
    rows.append({'case': fid, 'kind': 'fault', 'what': what, 'gate': gate, 'ok': ok, 'failing': fails, 'reason': r['reasons'].get(gate), 'legacy': lg})
  n_f = sum(1 for x in rows if x['kind'] == 'fault'); n_r = len(rows) - n_f
  print('RIG_FAULTS %d/%d faults caught, %d/%d real bodies pass' % (sum(x['ok'] for x in rows if x['kind'] == 'fault'), n_f, sum(x['ok'] for x in rows if x['kind'] == 'real'), n_r))
  if '--json' in a: json.dump(rows, open(a[a.index('--json') + 1], 'w'), indent=1)
  if not keep: shutil.rmtree(D, ignore_errors=True)
  sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
