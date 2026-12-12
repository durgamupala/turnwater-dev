#!/usr/bin/env python3
"""Planted-fault tests for nature/animal_check.py (same pattern as humans/qa/tests/rig_faults.py: plant each fault in
its own copy of a real rigged animal, its own gate must go red with a reason; every real animal must PASS).
  python3 tools/pipes/nature/tests/animal_faults.py --body GOAT_bl.glb [--real A_bl.glb B_bl.glb ...] [--keep DIR] [--json OUT]
Faults are written straight into the glb's own data, as a broken exporter or a hand edit would leave them.
Exit 1 if any fault is missed or a real animal fails."""
import os, sys, json, shutil, tempfile
import numpy as np
T = os.path.dirname(os.path.abspath(__file__)); NAT = os.path.dirname(T)
sys.path.insert(0, NAT); sys.path.insert(0, os.path.join(NAT, '..', 'humans', 'qa'))
import glbio as G, animal_check as AC

# ---------------------------------------------------------------- helpers on the glb's own data
def anim(g, name): return next(a for a in g.J['animations'] if a['name'] == name)
def chan(g, clip, node, path):
  a = anim(g, clip); N = g.names()
  for c in a['channels']:
    if N[c['target']['node']] == node and c['target']['path'] == path: return a['samplers'][c['sampler']]
  raise KeyError((clip, node, path))
def tw_get(g):
  for n in g.J['nodes']:
    if (n.get('extras') or {}).get('tw'): return n, json.loads(n['extras']['tw']) if isinstance(n['extras']['tw'], str) else n['extras']['tw']
def tw_set(g, n, tw): n['extras']['tw'] = json.dumps(tw)
def root(g): return [i for i in range(len(g.J['nodes'])) if i not in g.parents()][0]
def rig(g): return G.Rig(g)
def vweights(g, fn):
  """fn(rig, rest positions, J, W) -> (J, W) for all vertices; written back raw (no normalising)."""
  r = rig(g); P0 = r.skin(r.world()); J, W = fn(r, P0, r.Jraw.copy(), r.Wraw.copy())
  for a, b, pr in r.prim_ranges:
    at = pr['attributes']; g.write(at['JOINTS_0'], J[a:b, :4]); g.write(at['WEIGHTS_0'], W[a:b, :4])
def side_leg(r, k): return r.jn.index(k)
def rest_rot(g, node): return G.q2m(g.J['nodes'][g.find(node)].get('rotation', [0, 0, 0, 1]))

# ---------------------------------------------------------------- the faults
def f_scale_node(g): g.J['nodes'][root(g)]['scale'] = [0.01, 0.01, 0.01]          # exported under a 0.01 node (FBX habit)
def f_scale_cm(g):                                                                  # whole rig and mesh in centimetres
  r = rig(g); sk = g.J['skins'][0]; ibm = g.read(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
  for n in g.J['nodes']:
    if 'translation' in n: n['translation'] = [100 * x for x in n['translation']]
  for a, b, pr in r.prim_ranges: p = pr['attributes']['POSITION']; g.write(p, g.read(p) * 100)
  S1, S2 = np.diag([100, 100, 100, 1.0]), np.diag([0.01, 0.01, 0.01, 1.0]); ibm = np.stack([S1 @ m @ S2 for m in ibm])
  g.write(sk['inverseBindMatrices'], ibm.transpose(0, 2, 1).reshape(len(ibm), 16))
  for a in g.J['animations']:
    for c in a['channels']:
      if c['target']['path'] == 'translation': s = a['samplers'][c['sampler']]; g.write(s['output'], g.read(s['output']) * 100)
def f_missing_foot(g): g.J['nodes'][g.find('foot_HL')]['name'] = 'foot.HL'          # Blender-style name: the IK foot is gone
def f_clip_missing(g): g.J['animations'] = [a for a in g.J['animations'] if a['name'] != 'graze']   # dropped on export
def f_weights_sum(g):                                                               # left thigh influences dropped, not renormalised
  def fn(r, P, J, W):
    k = r.jn.index('leg_HL_upper'); m = (J[:, :4] == k).any(1) & (W[:, :4].max(1) < 0.95); W[m] *= 0.7; return J, W
  vweights(g, fn)
def f_cross_side(g):                                                                # right haunch flesh follows the LEFT hind leg
  def fn(r, P, J, W):
    k = r.jn.index('leg_HL_upper'); kr = r.jn.index('leg_HR_upper'); hw = np.abs(P[:, 0]).max()
    m = (P[:, 0] < -0.3 * hw) & ((r.Ji == kr) & (r.W > 0.5)).any(1)
    m &= np.cumsum(m) <= max(50, int(0.01 * len(P)))
    c = np.argmin(W[:, :4], 1); J[m, c[m]] = k; W[m, :4] *= 0.5 / np.maximum(W[m, :4].sum(1) - W[m, c[m]], 1e-9)[:, None]; W[m, c[m]] = 0.5
    return J, W
  vweights(g, fn)
def f_stray(g):                                                                     # one left-thigh vertex weighted 0.5 to the right FRONT hoof
  def fn(r, P, J, W):
    Wd = r.world(); th = Wd[r.joints[r.jn.index('leg_HL_upper')]][:3, 3]; v = int(np.argmin(np.linalg.norm(P - th - np.array([0.05, 0, 0]), axis=1)))
    k = int(np.argmin(W[v, :4])); J[v, k] = r.jn.index('foot_FR'); W[v, :4] *= 0.5 / max(W[v, :4].sum() - W[v, k], 1e-9); W[v, k] = 0.5; return J, W
  vweights(g, fn)
def f_facing(g):                                                                    # rig turned 180 deg: walks tail-first
  n = g.J['nodes'][root(g)]; n['rotation'] = [0.0, 1.0, 0.0, 0.0]
def f_sink(g):                                                                      # walk: whole body 20% of its height lower
  s = chan(g, 'walk', 'pelvis', 'translation'); v = g.read(s['output']); r = rig(g); H = r.skin(r.world())[:, 1].max()
  par = g.parents(); pi = g.find('pelvis'); M = np.eye(3)
  i = pi
  while i in par: i = par[i]; M = G.trs(g.J['nodes'][i])[:3, :3] @ M
  v = v + np.linalg.solve(M, np.array([0, -0.2 * H, 0])); g.write(s['output'], v)
def f_knee(g):                                                                      # walk: left hock's hinge axis sign flipped
  s = chan(g, 'walk', 'leg_HL_lower', 'rotation'); q = g.read(s['output']).astype(np.float64)   # (retarget/export sign error):
  q[:, :3] *= -1; g.write(s['output'], q)                                                        # every key's rotation inverted
def f_tear(g):                                                                      # trot: spine joint 1 scaled 2x (bad bake)
  s = chan(g, 'trot', 'spine_1', 'scale'); v = g.read(s['output']); g.write(s['output'], v * 2.0)
def f_fps(g):                                                                       # walk keys written at 24 fps but timed for 60
  seen = set()
  for sm in anim(g, 'walk')['samplers']:
    if sm['input'] in seen: continue
    seen.add(sm['input']); g.write(sm['input'], g.read(sm['input']) * 2.5)
def f_speed(g):                                                                     # speed data 3x the real stride speed
  n, tw = tw_get(g); tw['clips']['walk']['speed_mps'] *= 3; tw_set(g, n, tw)
def f_loop(g):                                                                      # walk ends 30% early: the loop pops
  seen = set()
  for sm in anim(g, 'walk')['samplers']:
    for k in ('input', 'output'):
      a = sm[k]
      if a in seen: continue
      seen.add(a); acc = g.J['accessors'][a]; acc['count'] = int(acc['count'] * 0.7)
      if k == 'input': v = g.read(a); acc['min'], acc['max'] = [float(v.min())], [float(v.max())]
def f_rest_clip(name):                                                              # a clip exported in the rest pose (no keys baked)
  def f(g):
    N = g.names()
    for c in anim(g, name)['channels']:
      s = anim(g, name)['samplers'][c['sampler']]; nd = g.J['nodes'][c['target']['node']]; v = g.read(s['output'])
      rest = {'rotation': nd.get('rotation', [0, 0, 0, 1]), 'translation': nd.get('translation', [0, 0, 0]), 'scale': nd.get('scale', [1, 1, 1])}[c['target']['path']]
      g.write(s['output'], np.tile(rest, (len(v), 1)))
  return f

FAULTS = [  # (id, what, plant, gate that must fail)
  ('scale_node', 'whole animal under a 0.01 scale node', f_scale_node, 'units'),
  ('scale_cm', 'rig, mesh and clips in centimetres', f_scale_cm, 'units'),
  ('missing_foot', 'foot_HL exported as foot.HL (IK foot missing)', f_missing_foot, 'bones'),
  ('clip_missing', 'graze clip dropped on export', f_clip_missing, 'clips'),
  ('weights_sum', 'left thigh weights sum to 0.7 (influences dropped, not renormalised)', f_weights_sum, 'weights'),
  ('cross_side', 'right haunch flesh weighted 0.5 to the left hind leg', f_cross_side, 'side'),
  ('stray_vertex', 'one left-thigh vertex weighted 0.5 to the right front hoof', f_stray, 'far'),
  ('facing', 'rig turned 180 deg (walks tail-first)', f_facing, 'facing'),
  ('sink', 'walk: body 20% of its height into the ground', f_sink, 'ground'),
  ('hock_backward', 'walk: left hind leg bends the wrong way (sign error)', f_knee, 'hinge'),
  ('tear', 'trot: spine_1 scaled 2x (bad bake)', f_tear, 'stretch'),
  ('fps', 'walk keys stretched 2.5x in time (24 vs 60 fps)', f_fps, 'slide'),
  ('speed_data', 'walk speed_mps 3x what the legs do', f_speed, 'slide'),
  ('loop_cut', 'walk cut 30% short (loop pops)', f_loop, 'loop'),
  ('graze_rest', 'graze exported in the rest pose (head never goes down)', f_rest_clip('graze'), 'behaviour'),
  ('lie_rest_pose', 'lie_rest exported in the rest pose (never lies down)', f_rest_clip('lie_rest'), 'behaviour'),
]

def main():
  a = sys.argv[1:]
  body = a[a.index('--body') + 1]; reals = []
  if '--real' in a:
    i = a.index('--real') + 1
    while i < len(a) and not a[i].startswith('--'): reals.append(a[i]); i += 1
  keep = a[a.index('--keep') + 1] if '--keep' in a else None
  D = keep or tempfile.mkdtemp(); os.makedirs(D, exist_ok=True); bad = 0; rows = []
  for p in [body] + [x for x in reals if x != body]:
    r = AC.run(p); ok = r['verdict'] == 'PASS'; bad += not ok
    print('ok  ' if ok else 'FAIL', 'real', os.path.basename(p), r['verdict'], r['reasons'] or '')
    rows.append({'case': os.path.basename(p), 'kind': 'real', 'ok': ok, 'reasons': r['reasons']})
  for fid, what, plant, gate in FAULTS:
    g = G.Glb(body); plant(g); fp = os.path.join(D, '%s.glb' % fid); g.save(fp)
    try: r = AC.run(fp)
    except Exception as e: r = {'verdict': 'ERROR', 'gates': {}, 'reasons': {gate: 'check crashed: %r' % e}}
    fails = [k for k, v in r['gates'].items() if not v]; ok = gate in fails and bool(r['reasons'].get(gate)); bad += not ok
    print('ok  ' if ok else 'MISS', fid, '->', gate, 'FAIL' if gate in fails else 'pass', '| all failing:', fails)
    print('      ', r['reasons'].get(gate, '(no reason)'))
    rows.append({'case': fid, 'kind': 'fault', 'what': what, 'gate': gate, 'ok': ok, 'failing': fails, 'reason': r['reasons'].get(gate)})
  nf = sum(1 for x in rows if x['kind'] == 'fault')
  print('ANIMAL_FAULTS %d/%d faults caught, %d/%d real animals pass' % (sum(x['ok'] for x in rows if x['kind'] == 'fault'), nf, sum(x['ok'] for x in rows if x['kind'] == 'real'), len(rows) - nf))
  if '--json' in a: json.dump(rows, open(a[a.index('--json') + 1], 'w'), indent=1)
  if not keep: shutil.rmtree(D, ignore_errors=True)
  sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
