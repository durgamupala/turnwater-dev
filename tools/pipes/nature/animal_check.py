#!/usr/bin/env python3
"""Animal rig + gait check on the EXPORTED glb, played the way the game plays it (numpy, no Blender).
quad_rig.py judges its rig inside Blender before export; this judges what actually ships: the glb's own skin, bind
matrices, weights and baked clips, read through humans/qa/glbio.py (three.js rules: clips set LOCAL transforms,
first 4 weights normalised). Planted-fault tests: nature/tests/animal_faults.py.
  python3 animal_check.py ANIMAL_bl.glb [out.json]          -> prints ANIMAL_CHECK <verdict> and the failing gates
Gates (each must be able to go red; see the fault tests):
  units     rest body length vs species scale_to_total_m (centimetre exports, a stray 0.01 node scale)
  bones     pelvis, head, every leg chain and every tw.foot_bones joint present in the skin
  clips     every gait/behaviour clip the species needs is in the file, and tw.clips matches the file
  weights   raw skin weights sum to 1 (exporters that drop influences without renormalising)
  side      flesh on one side of the body moved by the other side's leg
  far       a vertex moved by a bone far away (stray weights: one thigh vertex following a front hoof)
  facing    head at +Z (glTF forward), above the hips' line
  stretch   skin edge stretch p98 <= 2.4 in every clip (1.25 in standing clips), no collapse (p1 >= 0.2)
  ground    no part sinks more than 4% of height below the ground
  hinge     no leg joint bends the wrong way (retarget / sign error: knee or hock folding backward)
  slide     planted feet move back at the clip's speed_mps (in-place gaits): wrong export fps or wrong speed data
  loop      looping clips end where they start
  behaviour graze/feed reach the ground, lie_rest/ruminate bring the hips down, howl lifts the head
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'humans', 'qa'))
import glbio as G

GAITS = ('walk', 'trot', 'gallop', 'stalk_walk')
STANDING = ('idle', 'alert')
LIMITS = {'units': (0.8, 1.25), 'wsum_tol': 0.02, 'wsum_share': 0.001, 'side_w': 0.2, 'side_share': 0.0005, 'far_w': 0.2,
          'far_k': 0.3, 'stretch': 2.4, 'stretch_stand': 1.25, 'collapse': 0.2, 'sink': 0.04, 'hinge_deg': 12.0,
          'slide': (0.6, 1.6), 'loop': 0.02, 'lie_hip': 0.88, 'howl': 1.1}

def species(sid):
  try:
    for s in json.load(open(os.path.join(HERE, 'species.json')))['animals']:
      if s['id'] == sid: return s
  except Exception: pass
  return {}

def tw_of(g):
  for n in g.J['nodes']:
    t = (n.get('extras') or {}).get('tw')
    if t: return json.loads(t) if isinstance(t, str) else t
  return {}

def run(path, sp=None):
  g = G.Glb(path); r = G.Rig(g); tw = tw_of(g); S = sp if sp is not None else species(tw.get('species', ''))
  N = r.N; jn = r.jn; gates = {}; why = {}; st = {}
  def gate(k, ok, msg=''):
    gates[k] = gates.get(k, True) and bool(ok)
    if not ok: why.setdefault(k, msg)
  idx = {n: i for i, n in enumerate(jn)}
  W0 = r.world(); P0 = r.skin(W0)
  lo, hi = P0.min(0), P0.max(0); H = float(hi[1] - max(lo[1], 0.0)); TOT = float(hi[2] - lo[2]); HW = float(hi[0] - lo[0]) / 2
  st.update(length_m=round(TOT, 3), height_m=round(H, 3))
  # ---- units
  want = S.get('scale_to_total_m')
  if want: gate('units', LIMITS['units'][0] * want < TOT < LIMITS['units'][1] * want, 'body %.3f m long, species %.2f m (units or a stray node scale)' % (TOT, want))
  else: gate('units', 0.05 < TOT < 40, 'body %.3f m long' % TOT)
  # ---- bones
  legs = sorted({n.split('_')[1] for n in jn if n.startswith('leg_') and n.endswith('_upper')})
  need = ['pelvis', 'head'] + ['leg_%s_%s' % (k, p) for k in ('FL', 'FR', 'HL', 'HR')[:max(4, len(legs))] for p in ('upper', 'lower')]
  need += list((tw.get('foot_bones') or {}).values()) or ['foot_%s' % k for k in ('FL', 'FR', 'HL', 'HR')]
  miss = [n for n in need if n not in idx]
  gate('bones', not miss, 'missing skin joints: %s' % miss)
  # ---- clips
  C = G.Clips(g); body = S.get('body') or {}
  want_c = set(body.get('gaits', ['walk'])) | {'idle', 'graze', 'alert'} | set(body.get('extra_clips', []))
  have = set(C.clips); twc = set((tw.get('clips') or {}))
  gate('clips', not (want_c - have) and not (twc ^ have), 'missing in file: %s; tw.clips vs file: %s' % (sorted(want_c - have), sorted(twc ^ have)))
  # ---- weights
  ws = r.Wraw.sum(1); bad = np.abs(ws - 1) > LIMITS['wsum_tol']; st['weight_sum_bad_share'] = round(float(bad.mean()), 5)
  gate('weights', bad.mean() <= LIMITS['wsum_share'] and np.isfinite(r.Wraw).all(), '%.2f%% of vertices have weights summing to %.2f-%.2f' % (100 * bad.mean(), ws.min(), ws.max()))
  # ---- bone segments at rest (joint -> its first child joint)
  jp = np.array([W0[j][:3, 3] for j in r.joints]); kids = {}
  for k, j in enumerate(r.joints):
    for c in g.J['nodes'][j].get('children', []):
      if c in r.joints: kids.setdefault(k, []).append(r.joints.index(c))
  seg_b = np.array([jp[kids[k][0]] if k in kids else jp[k] for k in range(len(jp))])
  # ---- side: a leg's weight on flesh across the midline
  side = np.array([np.sign(jp[k][0]) if jn[k].startswith(('leg_', 'foot_')) and abs(jp[k][0]) > 0.05 * HW else 0 for k in range(len(jn))])
  sv = np.sign(P0[:, 0]) * (np.abs(P0[:, 0]) > 0.15 * HW)
  wrong = np.zeros(len(P0))
  for c in range(r.Ji.shape[1]):
    s_ = side[r.Ji[:, c]]; wrong += np.where((s_ != 0) & (sv != 0) & (s_ != sv), r.W[:, c], 0)
  sh = float((wrong > LIMITS['side_w']).mean()); st['cross_side_share'] = round(sh, 5)
  gate('side', sh <= LIMITS['side_share'], '%d vertices (%.2f%%) moved > %.0f%% by the other side\'s leg' % (int((wrong > LIMITS['side_w']).sum()), 100 * sh, 100 * LIMITS['side_w']))
  # ---- far: distance from a vertex to the segment of a bone that moves it
  def segdist(p, a, b):
    ab = b - a; t = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1); return np.linalg.norm(p - (a + t[..., None] * ab), axis=-1)
  # a leaf bone (head, foot, tail tip) is a point: its reach is its own flesh (horns, muzzle), from the vertices it
  # mostly owns (p95 of their distance x1.5), never less than far_k of the body length
  # the bone that owns a vertex = the NEAREST of its influences (a planted stray weight of 0.5 out-weighed the thigh's
  # 0.48 and became the 'owner' when ownership was the biggest weight: the stray-vertex fault passed, 12 Dec)
  # (only influences of >= 0.3 can own: a hanging belly's nearest bone is the thigh at 0.23, its owner the spine at 0.45)
  DI = np.stack([segdist(P0, jp[r.Ji[:, c]], seg_b[r.Ji[:, c]]) for c in range(r.Ji.shape[1])], 1); DI[r.W < np.minimum(0.3, r.W.max(1, keepdims=True))] = np.inf
  dom = np.argmin(DI, 1); dJ = r.Ji[np.arange(len(P0)), dom]; dd = DI[np.arange(len(P0)), dom]; reach = np.full(len(jn), LIMITS['far_k'] * TOT)
  for k in np.unique(dJ): reach[k] = max(reach[k], 1.5 * float(np.percentile(dd[dJ == k], 95)))
  st['bone_reach_m'] = {jn[k]: round(float(reach[k]), 3) for k in range(len(jn)) if reach[k] > LIMITS['far_k'] * TOT}
  # heat weights blend neighbours (neck into the horn base, shoulder into the chest), so a weight is only stray when
  # it is out of reach AND its bone is more than 2 hops in the skeleton from the bone that owns the vertex
  par = {}
  for k, j in enumerate(r.joints):
    for c in g.J['nodes'][j].get('children', []):
      if c in r.joints: par[r.joints.index(c)] = k
  def chain(k):
    out = [k]
    while out[-1] in par: out.append(par[out[-1]])
    return out
  ch = [chain(k) for k in range(len(jn))]; HOP = np.zeros((len(jn), len(jn)), int)
  for a in range(len(jn)):
    for b in range(len(jn)):
      com = next(x for x in ch[a] if x in ch[b]) if set(ch[a]) & set(ch[b]) else None
      HOP[a, b] = (ch[a].index(com) + ch[b].index(com)) if com is not None else 99
  far_n = 0; far_ex = None
  for c in range(r.Ji.shape[1]):
    m = r.W[:, c] > LIMITS['far_w']; k = r.Ji[m, c]; d = segdist(P0[m], jp[k], seg_b[k]); f = (d > reach[k]) & (HOP[k, dJ[m]] > 2)
    far_n += int(f.sum())
    if f.any() and far_ex is None: v = np.where(m)[0][f][0]; far_ex = (int(v), jn[int(r.Ji[v, c])], round(float(d[f][0]), 3))
  st['far_vertices'] = far_n
  gate('far', far_n == 0, '%d vertices moved by a bone beyond its reach (e.g. vertex %s by %s, %s m)' % (far_n, *(far_ex or ('?', '?', '?'))))
  # ---- facing
  if 'head' in idx and 'pelvis' in idx:
    hz, pz = jp[idx['head']][2], jp[idx['pelvis']][2]; gate('facing', hz > pz, 'head at z %.2f behind pelvis %.2f: the animal faces backward' % (hz, pz))
  # ---- play every clip
  E = r.E; rl = np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1); okE = rl > 1e-3 * TOT
  legs4 = [k for k in ('FL', 'FR', 'HL', 'HR') if 'leg_%s_lower' % k in idx]
  feet = {k: (tw.get('foot_bones') or {}).get(k, 'foot_' + k) for k in legs4}
  def bend(Wd, k):   # signed knee/hock angle in the body's side plane (y, z): + = joint ahead of the hip-foot line
    a, b, c = (Wd[r.joints[idx[n]]][:3, 3] for n in ('leg_%s_upper' % k, 'leg_%s_lower' % k, feet[k]))
    u, v = b - a, c - b; cr = u[1] * v[2] - u[2] * v[1]
    return float(np.degrees(np.arctan2(cr, (u[1:] * v[1:]).sum())))
  rest_bend = {k: bend(W0, k) for k in legs4 if feet[k] in idx}
  head_v = r.W[:, 0] > 0; head_v = np.zeros(len(P0), bool)
  if 'head' in idx: head_v = (r.W * (r.Ji == idx['head'])).sum(1) > 0.5
  # the snout = the most forward 3% of the head's own flesh (ears and horns are higher than the muzzle at rest)
  if head_v.any(): head_v &= P0[:, 2] >= np.percentile(P0[head_v, 2], 97)
  rest_head_lo = float(P0[head_v, 1].min()) if head_v.any() else None; rest_head_hi = float(P0[head_v, 1].mean()) if head_v.any() else None
  rest_hip = float(jp[idx['pelvis']][1]) if 'pelvis' in idx else None
  feed = body.get('feed_m')
  cs = {}
  for name in sorted(have):
    t0, t1 = C.span(name); meta = (tw.get('clips') or {}).get(name, {}); n = 24 if name in GAITS else 12
    ts = np.linspace(t0, t1, n + 1); smax = []; smin = []; zmin = []; hb = {k: [] for k in rest_bend}; fz = {k: [] for k in feet}; hl = []; hh = []; hp = []; poses = []
    for t in ts:
      smp = C.sample(name, t); loc = {}
      for i, nd in enumerate(g.J['nodes']):
        o = smp.get(N[i])
        if not o: continue
        L = dict(nd); L.pop('matrix', None)
        for kk in ('translation', 'rotation', 'scale'):
          if kk in o: L[kk] = [float(x) for x in o[kk]]
        loc[i] = G.trs(L)
      Wd = r.world(loc); p = r.skin(Wd); poses.append(p)
      el = np.linalg.norm(p[E[:, 0]] - p[E[:, 1]], axis=1)[okE] / rl[okE]; smax.append(float(np.percentile(el, 98))); smin.append(float(np.percentile(el, 1)))
      zmin.append(float(p[:, 1].min()))
      for k in rest_bend: hb[k].append(bend(Wd, k))
      for k in feet:
        if feet[k] in idx: fz[k].append(Wd[r.joints[idx[feet[k]]]][:3, 3].copy())
      if head_v.any(): hl.append(float(p[head_v, 1].min())); hh.append(float(p[head_v, 1].mean()))
      if rest_hip is not None: hp.append(float(Wd[r.joints[idx['pelvis']]][1, 3]))
    c = {'stretch_p98': round(max(smax), 2), 'collapse_p1': round(min(smin), 2), 'ground_min_m': round(min(zmin), 4)}
    lim = LIMITS['stretch_stand'] if name in STANDING else LIMITS['stretch']
    gate('stretch', c['stretch_p98'] <= lim and c['collapse_p1'] >= LIMITS['collapse'], '%s: skin stretch p98 %.2f (limit %.2f), collapse p1 %.2f' % (name, c['stretch_p98'], lim, c['collapse_p1']))
    gate('ground', c['ground_min_m'] >= -LIMITS['sink'] * H, '%s: sinks %.3f m below the ground' % (name, -c['ground_min_m']))
    # hinge: the joint may straighten, never fold the other way past the hinge limit
    for k, a_ in hb.items():
      s0 = np.sign(rest_bend[k]) or 1.0; worst = float(min(s0 * np.array(a_)))
      c.setdefault('hinge_min_deg', {})[k] = round(worst, 1)
      gate('hinge', worst > -LIMITS['hinge_deg'], '%s: leg %s bends %.0f deg the wrong way (rest bend %.0f)' % (name, k, -worst, rest_bend[k]))
    # slide: in an in-place gait the planted foot travels back (-Z) at speed_mps
    if name in GAITS and meta.get('speed_mps') and len(ts) > 2:
      dt = ts[1] - ts[0]; rat = []
      for k, Ps in fz.items():
        if len(Ps) < 3: continue
        Ps = np.array(Ps); y = Ps[:, 1]; low = y <= y.min() + 0.02 * H
        v = np.diff(Ps[:, 2]) / dt; stance = low[:-1] & low[1:]
        if stance.sum() >= 2: rat.append(float(-np.median(v[stance]) / meta['speed_mps']))
      if rat:
        c['stance_speed_ratio'] = round(float(np.median(rat)), 2)
        gate('slide', LIMITS['slide'][0] < c['stance_speed_ratio'] < LIMITS['slide'][1], '%s: planted feet move back at %.2fx the clip speed %.2f m/s (feet skate: export fps or speed data wrong)' % (name, c['stance_speed_ratio'], meta['speed_mps']))
    if meta.get('loop'):
      d = float(np.linalg.norm(poses[0] - poses[-1], axis=1).max()); c['loop_gap_m'] = round(d, 4)
      gate('loop', d <= LIMITS['loop'] * TOT, '%s: ends %.3f m from where it starts (pops when it loops)' % (name, d))
    # behaviour
    if name in ('graze', 'feed_tear') and hl and rest_head_lo is not None:
      reach = (feed + 0.11 * H) if (name == 'graze' and feed) else 0.15 * H
      c['head_low_m'] = round(min(hl), 3); gate('behaviour', min(hl) < max(reach, 0.25 * H), '%s: snout lowest %.2f m, never reaches the food (%.2f m)' % (name, min(hl), max(reach, 0.25 * H)))
    if name in ('lie_rest', 'ruminate') and hp:
      c['hip_max_m'] = round(max(hp), 3); gate('behaviour', max(hp) < LIMITS['lie_hip'] * rest_hip, '%s: hips stay at %.2f m of %.2f standing: not lying' % (name, max(hp), rest_hip))
    if name == 'howl' and hh and rest_head_hi is not None:
      c['head_high_m'] = round(max(hh), 3); gate('behaviour', max(hh) > LIMITS['howl'] * rest_head_hi, 'howl: snout at %.2f m, rest %.2f: muzzle never rises' % (max(hh), rest_head_hi))
    cs[name] = c
  st['clips'] = cs
  for k in ('units', 'bones', 'clips', 'weights', 'side', 'far', 'facing', 'stretch', 'ground', 'hinge', 'slide', 'loop', 'behaviour'): gates.setdefault(k, True)
  return {'verdict': 'PASS' if all(gates.values()) else 'FIX', 'gates': gates, 'reasons': why, 'stats': st}

if __name__ == '__main__':
  res = run(sys.argv[1])
  if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], 'w'), indent=1)
  print('ANIMAL_CHECK', res['verdict'], [k for k, v in res['gates'].items() if not v], json.dumps(res['reasons'])[:600])
