# Nature pipeline, plant checks (numpy only, no Blender): every geometry/use check plant.py gates a tree, herb or crop
# on. plant.py gathers the arrays from the built LODs and calls these; nature/plant_checks_test.py plants a fault for
# each one (a broken tree or crop the check must catch) and runs the pipeline's own good shapes through them.
# Each check returns a list of issue strings (empty = pass). Thresholds live here, next to the reason for them.
import math
import numpy as np

# ---------------------------------------------------------------- leaves and foliage
def cutout(alpha, name='leaf'):
  # a leaf material whose image alpha is (nearly) all opaque renders every card as a full rectangle (Poly Haven glTF
  # downloads drop the alpha map, 11 Dec; phfetch.py merges it back)
  a = np.asarray(alpha, np.float32).ravel()
  if not len(a): return []
  sh = float((a > 0.95).mean()); cut = float((a < 0.5).mean())
  # a real map cuts something; mostly-modelled petals cut little (heliophila: 6% cut, 94% opaque, 12 Dec). Missing
  # alpha = nothing cut at all, which is what this guards against.
  return ['leaf material %s has no cut-out (%.0f%% opaque, %.1f%% cut)' % (name, 100 * sh, 100 * cut)] if cut < 0.02 else []

def foliage(n_leaf_faces, kind):
  if not n_leaf_faces and kind in ('tree', 'herb', 'crop', 'fern', 'flower'):
    return ['no foliage: LOD0 has no leaf faces (a bare tree passed, 11 Dec)']
  return []

# ---------------------------------------------------------------- trunk
def trunk_of(bark_verts, H):
  # section near the ground from bark (non-leaf) verts: centre and 80th-percentile radius in the 5-12% height band
  B = np.asarray(bark_verts, np.float64).reshape(-1, 3)
  if not len(B): return None
  band = B[(B[:, 2] > 0.05 * H) & (B[:, 2] < 0.12 * H)]
  if len(band) < 6: return None
  c = band[:, :2].mean(0); r = float(np.percentile(np.linalg.norm(band[:, :2] - c, axis=1), 80))
  return {'x': float(c[0]), 'y': float(c[1]), 'r': r, 'bark_top': float(B[:, 2].max()), 'bark_min': float(B[:, 2].min())}

def trunk(T, kind, H, grow=None):
  # a tree must have a trunk the game can fell, climb and collide with, of the species' girth
  if kind != 'tree': return []
  if T is None: return ['tree has no trunk: no bark in the 5-12% height band (nothing to fell, climb or collide with)']
  iss = []
  if T['r'] < 0.03: iss.append('trunk section not found (r %.3f m)' % T['r'])
  if T.get('bark_min', 0.0) > 0.02 * H + 0.02:
    iss.append('trunk floats %.2f m above the ground (bark starts there; something else touches the ground)' % T['bark_min'])
  if grow and grow.get('trunk_d_m'):
    d = 2 * T['r']; want = grow['trunk_d_m']
    # measured over the 5-12% band (root flare below it), 80th percentile of the ring: within -40% / +60% of the spec
    if not 0.6 * want <= d <= 1.6 * want: iss.append('trunk %.2f m across, species %.2f m' % (d, want))
  # slenderness (height / diameter): real open-grown trees ~10-80 (apple ~20, oak ~20, birch ~45); a broomstick
  # (> 150) or a stump-pillar (< 6) is a broken build whatever the spec says
  if T['r'] >= 0.03:
    sl = H / (2 * T['r'])
    if not 6 <= sl <= 150: iss.append('trunk proportions wrong: height %.1f x its diameter' % sl)
  return iss

def lean(V, H, crownR, T):
  # upright: crown centre over the base (rooted trees are judged on lean, never on footprint balance)
  if T is None: return []
  V = np.asarray(V, np.float64).reshape(-1, 3); foot = V[V[:, 2] < 0.04 * H]
  if len(foot) and np.linalg.norm(V[:, :2].mean(0) - foot[:, :2].mean(0)) > 0.35 * crownR + 0.1:
    return ['leans: crown centre far from its base']
  return []

# ---------------------------------------------------------------- height and crown proportions
def height(H, spec):
  # the built plant must be the species' height (stages, yields, reach and the wood mass all scale from it)
  want = (spec.get('crop') or {}).get('height_m') or spec.get('height_m')
  if not want: return []
  tol = 0.15 if spec.get('kind') == 'crop' else 0.3
  if not (1 - tol) * want <= H <= (1 + tol) * want: return ['height %.2f m, species %.2f m' % (H, want)]
  return []

def crown(leaf_c, H, grow):
  # grown trees: foliage sits in the crown (from the crown base up), as wide as the species' crown
  if not grow or leaf_c is None or not len(leaf_c): return []
  C = np.asarray(leaf_c, np.float64).reshape(-1, 3); iss = []
  low = float(np.percentile(C[:, 2], 2)); cb = grow['crown_base_m']
  if low < 0.5 * cb: iss.append('leaves down the trunk: lowest foliage %.2f m, crown base %.2f m' % (low, cb))
  ctr = np.median(C[:, :2], 0); w = 2 * float(np.percentile(np.linalg.norm(C[:, :2] - ctr, axis=1), 95)); want = 2 * grow['crown_rx_m']
  if not 0.5 * want <= w <= 1.6 * want: iss.append('crown %.1f m wide, species %.1f m' % (w, want))
  return iss

def leaves_on_wood(leaf_c, bark_verts, reach, chunk=2048):
  # grown trees: leaf cards are set on the branch tips. Twigs under min_branch_r_m are not modelled (the sprig photo
  # carries its own twig), so on the grown apple card centres sit 0.28 m (median) / 0.58 m (p95) from visible wood;
  # reach = sprig length + 0.1 m. Fail when the crown as a whole drifts off the wood (median) or a share of the cards
  # is flung clear of it (p95 > 2.5 x reach)
  if leaf_c is None or not len(leaf_c) or bark_verts is None or not len(bark_verts): return []
  C = np.asarray(leaf_c, np.float64).reshape(-1, 3); B = np.asarray(bark_verts, np.float64).reshape(-1, 3)
  if len(B) > 20000: B = B[np.random.default_rng(0).choice(len(B), 20000, replace=False)]
  d = np.empty(len(C))
  for i in range(0, len(C), chunk):
    d[i:i + chunk] = np.sqrt(((C[i:i + chunk, None, :] - B[None, :, :]) ** 2).sum(-1)).min(1)
  med, p95 = float(np.median(d)), float(np.percentile(d, 95))
  if med > reach or p95 > 2.5 * reach:
    return ['leaf cards float off the branches: %.2f m (median) / %.2f m (p95) from any wood, reach %.2f m' % (med, p95, reach)]
  return []

# ---------------------------------------------------------------- fruit
def fruit(F, pos, d_foliage, d_bark):
  # F: species fruit spec; pos: fruit centres as BUILT (read from the objects, never the planned list: 11 Dec every
  # apple sat at the origin while the plan passed); d_foliage / d_bark: distance from each centre to the nearest leaf
  # face / bark face. Fruit hangs from foliage, reachable from the ground for some, never inside or glued to wood.
  if not F: return []
  P = np.asarray(pos, np.float64).reshape(-1, 3); iss = []; rad = F['diam_m'] / 2
  if len(P) < F['count'] * 0.6: iss.append('only %d of %d fruit found a hanging place' % (len(P), F['count']))
  if not len(P): return iss
  if not (P[:, 2] < 2.1).any(): iss.append('no fruit reachable from the ground (<= 2.1 m): lower the crown band or add shake')
  df = np.asarray(d_foliage, np.float64); db = np.asarray(d_bark, np.float64)
  far = int((~np.isfinite(df) | (df > 0.06 + F['diam_m'])).sum())
  if far: iss.append('%d fruit float away from the foliage' % far)
  wood = int((np.isfinite(db) & (db < 0.8 * rad)).sum())
  if wood: iss.append('%d fruit sunk in the wood' % wood)
  low = int((P[:, 2] < rad).sum())
  if low: iss.append('%d fruit under the ground' % low)
  return iss

# ---------------------------------------------------------------- wind
def weld_ids(V, tol=1e-5):
  # one id per position: glTF export splits every vertex of a flat-shaded face (normals differ), so an imported card
  # or bark tube is a pile of loose quads unless its corners are matched by position
  V = np.asarray(V, np.float64).reshape(-1, 3)
  if not len(V): return np.zeros(0, np.int64)
  return np.unique(np.round(V / tol).astype(np.int64), axis=0, return_inverse=True)[1].ravel()

def parts(V, faces, tol=1e-5):
  # loose-part id per vertex, with coincident corners welded (12 Dec: plant.py flooded the imported, split mesh, so
  # every bark quad and every card segment got its own wind phase and the crown would tear apart in the wind)
  w = weld_ids(V, tol); n = int(w.max()) + 1 if len(w) else 0; lab = np.arange(n)
  a, b = [], []
  for f in faces:
    f = list(f)
    for i in range(len(f)): a.append(f[i]); b.append(f[(i + 1) % len(f)])
  if not a: return w
  a = w[np.asarray(a)]; b = w[np.asarray(b)]
  while True:
    m = np.minimum(lab[a], lab[b]); old = lab.copy()
    np.minimum.at(lab, a, m); np.minimum.at(lab, b, m); lab = lab[lab]
    if (lab == old).all(): break
  return np.unique(lab, return_inverse=True)[1][w]

def sway_values(V, H, cx, cy, crownR, kind, part, wood=None):
  # _SWAY per vertex: x height share, y flex (distance from the trunk axis vs crown radius), z phase per loose part.
  # wood (mask, trees): the trunk and branches move as one body (one phase; flex alone varies along them), so branch
  # joints never open; leaf cards and clusters keep a phase each and flutter out of step
  V = np.asarray(V, np.float64).reshape(-1, 3); part = np.asarray(part, np.int64)
  hs = np.clip(V[:, 2] / max(H, 1e-3), 0, 1); fl = np.clip(np.linalg.norm(V[:, :2] - np.array([cx, cy]), axis=1) / max(crownR, 1e-3), 0, 1)
  ph = np.random.default_rng(5).random(int(part.max()) + 1 if len(part) else 1)[part] if len(part) else np.zeros(0)
  if wood is not None and kind == 'tree' and len(ph): ph = np.where(np.asarray(wood, bool), 0.5, ph)
  if kind == 'tree': fl = np.where(hs < 0.25, fl * hs / 0.25, fl)   # the trunk foot never bends
  elif kind == 'crop': fl = hs                                     # every stalk bends from its own foot (12 Dec: the old
                                                                   # rule gave stalk feet at the patch edge full flex)
  else: fl = np.maximum(fl, hs)                                    # herbs bend from the ground up
  return np.stack([hs, fl, ph], 1).astype(np.float32)

def sway(V, H, S, kind, part, name='LOD0'):
  # the values the vertex shader reads must make a plant move like one: the root still, the tips free, the height
  # share true, and leaf clusters out of step (one phase for every card = the whole crown pumping in lockstep)
  if S is None: return ['no wind attribute on ' + name]
  V = np.asarray(V, np.float64).reshape(-1, 3); S = np.asarray(S, np.float64).reshape(-1, 3); iss = []
  if len(S) != len(V) or not np.isfinite(S).all(): return ['wind attribute on %s is broken (%d values for %d verts)' % (name, len(S), len(V))]
  if len(V) == 0: return iss
  if np.abs(S[:, 0] - np.clip(V[:, 2] / max(H, 1e-3), 0, 1)).max() > 0.05: iss.append('wind height share on %s does not follow the height' % name)
  foot = V[:, 2] < 0.03 * H
  if kind in ('tree', 'crop') and foot.any() and S[foot, 1].max() > 0.1: iss.append('wind bends the foot of %s (flex %.2f at the ground)' % (name, S[foot, 1].max()))
  top = V[:, 2] > 0.6 * H
  if top.any() and np.percentile(S[top, 1], 90) < 0.3: iss.append('wind cannot move the crown of %s (flex %.2f)' % (name, np.percentile(S[top, 1], 90)))
  if kind == 'tree':
    trunk = (V[:, 2] < 0.2 * H)
    if trunk.any() and np.percentile(S[trunk, 1], 50) > 0.3: iss.append('wind bends the trunk of %s like a stem' % name)
  # verts at one position must move together, or the mesh opens at every seam in the wind
  w = weld_ids(V); order = np.argsort(w, kind='stable'); ws = w[order]; Ss = S[order]
  same = ws[1:] == ws[:-1]
  if same.any():
    torn = int((np.abs(Ss[1:] - Ss[:-1]).max(1)[same] > 1e-4).sum())
    if torn: iss.append('wind tears %s apart: %d seams where joined verts sway differently' % (name, torn))
  pp = np.asarray(part, np.int64)
  if len(pp) == len(V) and len(np.unique(pp)) > 8:
    per = np.array([S[pp == k, 2].mean() for k in np.unique(pp)])
    per = per[np.abs(per - 0.5) > 1e-6]   # wood parts share the fixed phase 0.5 on purpose; judge the leaf clusters only
                                          # (a scanned pine's LOD1 has 372 bark parts and 30 cards: wood swamped the test)
    if len(per) > 8 and per.std() < 0.1: iss.append('wind phase the same on every leaf cluster of %s (whole crown sways in step)' % name)
  return iss

# ---------------------------------------------------------------- growth stages
def stages(st, kind):
  # [stage, age day, scale of the mature mesh]: the World Clock grows a plant through these in order, so days must
  # rise, the scale must never shrink, never pass full size, and the last stage must be the full plant
  if not st: return ['no growth stages']
  iss = []
  try: names = [s[0] for s in st]; days = [float(s[1]) for s in st]; scs = [float(s[2]) for s in st]
  except Exception: return ['growth stages malformed: %r' % (st[:2],)]
  if len(st) < 3: iss.append('only %d growth stages (needs at least young, growing and mature)' % len(st))
  if len(set(names)) != len(names): iss.append('growth stage names repeat')
  if any(d < 0 for d in days): iss.append('growth stage before day 0')
  for (a, da), (b, db) in zip(zip(names, days), zip(names[1:], days[1:])):
    if db <= da: iss.append('growth stage %s (day %g) does not come after %s (day %g)' % (b, db, a, da))
  for (a, sa), (b, sb) in zip(zip(names, scs), zip(names[1:], scs[1:])):
    if sb < sa: iss.append('plant shrinks from %s (%.2f) to %s (%.2f)' % (a, sa, b, sb))
  if any(s < 0 or s > 1.0001 for s in scs): iss.append('growth stage scale outside 0..1')
  if scs and abs(scs[-1] - 1.0) > 1e-3: iss.append('last growth stage is not the full plant (scale %.2f)' % scs[-1])
  # a stage that adds less than a day per 1% of growth on a woody plant is a typo (oak from 0.12 to 1.0 in a week)
  if kind == 'tree':
    for (a, da, sa), (b, db, sb) in zip(zip(names, days, scs), zip(names[1:], days[1:], scs[1:])):
      if sb - sa > 0.2 and (db - da) < 30: iss.append('tree grows %.0f%% in %g days (%s -> %s)' % (100 * (sb - sa), db - da, a, b))
  return iss

# ---------------------------------------------------------------- crops
def crop_stand(V, part, C, name='LOD0', stalk_cards=2):
  # V: verts of the stand; part: loose-part id per vertex (one card each, crossed pairs = one tiller); C: species crop
  # spec. Stalks stand on the ground, are the crop's height, and are sown at its real density.
  V = np.asarray(V, np.float64).reshape(-1, 3); pp = np.asarray(part, np.int64); iss = []
  if not len(V): return ['crop %s is empty' % name]
  ids, inv = np.unique(pp, return_inverse=True)
  base = np.full(len(ids), np.inf); top = np.full(len(ids), -np.inf)
  np.minimum.at(base, inv, V[:, 2]); np.maximum.at(top, inv, V[:, 2])
  # foot position of each card = mean xy of its lowest verts
  low = V[:, 2] <= base[inv] + 1e-4; cnt = np.bincount(inv[low], minlength=len(ids))
  cx = np.bincount(inv[low], V[low, 0], len(ids)) / np.maximum(cnt, 1); cy = np.bincount(inv[low], V[low, 1], len(ids)) / np.maximum(cnt, 1)
  fl = int((base > 0.01).sum()); sunk = int((base < -0.03).sum())
  if fl > max(1, 0.005 * len(ids)): iss.append('%d stalks of %s float above the ground' % (fl, name))
  if sunk > max(1, 0.005 * len(ids)): iss.append('%d stalks of %s start under the ground' % (sunk, name))
  ht = top - np.maximum(base, 0); h50 = float(np.median(ht)); want = C['height_m']
  if not 0.8 * want <= h50 <= 1.2 * want: iss.append('%s stalks %.2f m tall, crop %.2f m' % (name, h50, want))
  short = int((ht < 0.4 * want).sum())
  if short > 0.05 * len(ids): iss.append('%d stalks of %s stunted (< 40%% of the crop height)' % (short, name))
  # density in the middle half of the stand (a photo patch thins its margin out on purpose)
  x0, x1 = np.percentile(cx, [1, 99]); y0, y1 = np.percentile(cy, [1, 99]); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
  hw, hl = (x1 - x0) / 4, (y1 - y0) / 4; inner = (np.abs(cx - mx) <= hw) & (np.abs(cy - my) <= hl)
  if hw > 0.05 and hl > 0.05 and stalk_cards:
    dens = inner.sum() / stalk_cards / (4 * hw * hl); exp = C['plants_m2'] * (C['tillers'][0] + C['tillers'][1]) / 2
    if not 0.65 * exp <= dens <= 1.5 * exp: iss.append('%s sown at %.0f stalks/m2, crop %.0f' % (name, dens, exp))
  # rows: stalks follow the drills at the crop's row spacing (sown, not scattered)
  # (phase coherence of the feet across the rows: sown in drills ~0.6-0.75, broadcast/scattered ~0)
  if C.get('row_m') and len(ids) > 40:
    R = float(np.abs(np.exp(2j * np.pi * cy / C['row_m']).mean()))
    if R < 0.35: iss.append('%s stalks not in rows %.2f m apart (row coherence %.2f)' % (name, C['row_m'], R))
  return iss

# ---------------------------------------------------------------- budget and LODs
def budget(tris, src_tris, lod0, lod1=None):
  iss = []
  t0 = tris.get(lod0, 0)
  if t0 > 2.2 * src_tris: iss.append('LOD0 over budget: %d vs %d' % (t0, src_tris))
  if lod1 is not None:
    t1 = tris.get(lod1)
    if t1 is None: iss.append('no LOD1')
    elif t1 >= t0: iss.append('LOD1 not lighter than LOD0 (%d vs %d tris)' % (t1, t0))
  return iss
def texel_aspect(world_tris, uv_tris, img_wh, name='leaf', limit=1.6):
  """Cut-out cards must show their picture unsquashed (13 Dec: crop.py mapped square sprig cells onto cards 0.22 as wide:
  every stalk squeezed 4.5x, fields read as smears at any camera). Per triangle: the uv->world map's singular-value
  ratio (texel anisotropy), area-weighted median over the foliage. 1 = true aspect."""
  import numpy as np
  if not len(world_tris): return []
  W = np.asarray(world_tris, np.float64); U = np.asarray(uv_tris, np.float64) * np.asarray(img_wh, np.float64)
  e1, e2 = W[:, 1] - W[:, 0], W[:, 2] - W[:, 0]; d1, d2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
  det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; ok = np.abs(det) > 1e-9
  if not ok.any(): return []
  inv = np.stack([np.stack([d2[:, 1], -d2[:, 0]], 1), np.stack([-d1[:, 1], d1[:, 0]], 1)], 1) / np.where(ok, det, 1)[:, None, None]   # [[d1 d2]]^-1
  J = np.einsum('nij,njk->nik', np.stack([e1, e2], 2), inv)   # 3x2: world per texel
  s = np.linalg.svd(J[ok], compute_uv=False); an = s[:, 0] / np.maximum(s[:, 1], 1e-12)
  area = np.linalg.norm(np.cross(e1, e2), axis=1)[ok]; o = np.argsort(an); c = np.cumsum(area[o]); med = float(an[o][np.searchsorted(c, c[-1] / 2)])
  return ['%s: card pictures squashed %.1fx (texel aspect; true shape = 1.0)' % (name, med)] if med > limit else []
