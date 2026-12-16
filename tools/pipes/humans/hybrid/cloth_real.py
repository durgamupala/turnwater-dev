# Cloth realism for the W figure's garment (Duet, 15 Dec, CPU; numpy only, no scipy, as on the pods). On Wavecairn's
# Ama sheet the dressed figure still scored far below the real scan (scanned clothes -6.8, scan -2.6): scan_wear's
# garment is the body pushed out 4 mm, so it reads as a shrink-wrapped skin with a printed colour. Real cloth has weight
# (it hangs and folds), construction (seams, hems, stitching, a weave), a life (faded, pilled, dirty where it is used)
# and ease (it stands off the body over hollows and at loose hems). Four flags, each off by default, for the A/B:
#   CLOTH_FIT=1    ease: the cloth falls from the fullness above it (bust, shoulder blades, seat, thigh tops) and only
#                  slowly clings again, an outward membrane bridges the hollows between, loose hems flare a little;
#                  necklines and waistbands stay on the body. CLOTH_FIT_MM (max stand-off, 14), CLOTH_FLARE_MM (8)
#   (FIT or FOLDS) stiffness: the shell sinks over bumps under ~2 cm it copied from the body (nipples, bone edges);
#                  any point pushed into the body is eased back or set 1.5 mm off the skin (inside_body_sampled).
#   CLOTH_FOLDS=1  weight: gravity drape folds that grow from where the cloth hangs (shoulders, waistband) to the hem,
#                  compression folds at the elbows, knees and waist (zigzag rings, strongest on the bending side),
#                  tension lines fanning from the shoulder points and the hips. CLOTH_FOLDS_MM (5)
#   CLOTH_BUILD=1  construction: side, shoulder, underarm, inseam, outseam, crotch and armhole seams (sunken seam line,
#                  puckered allowance either side, a stitch line), turned hems with their stitch line, and the yarn at
#                  real-world scale (slubs along the grain, heather), into the albedo and a cloth roughness map.
#                  CLOTH_STITCH=hand (era I: running stitch, 5-7 mm, irregular) | machine (2.5 mm lock stitch);
#                  CLOTH_WEAVE=plain (hand-woven) | twill
#   CLOTH_WEAR=1   use: fading where sun and rubbing reach (shoulders, thigh fronts, knees, seat, edges), pilling where
#                  the arms and thighs rub, sweat at the armpits, centre back and collar, dirt at the hems, cuffs, seat and
#                  knees and on the lower legs, and a few loose threads at the hems (geometry). CLOTH_WEAR_AMT (1.0)
# Part 6 (15 Dec), each off by default too:
#   CLOTH_LAYER=1      a tunic over trousers becomes its own layer: split from the trousers at the colour line, pushed out
#                      (2 mm, CLOTH_LAYER_MM 6 more at the hem) so the hem hangs free, trousers continue under it
#                      (underlap), a contact shadow on the trousers below the hem
#   CLOTH_FOLDS_BIG=1  primary folds that read at field distance: broad (15 cm torso, 8 cm limbs), deep
#                      (CLOTH_FOLDS_BIG_MM 16 peak), only where the cloth is loose and below its support; deeper,
#                      broader bend-side folds at the elbows and knees; halves the small drape ripples
#   CLOTH_CHEST_SMOOTH=1  cloth bridges chest relief up to CLOTH_CHEST_CM (7) between the waist and the armpits (the
#                      elder's faint chest bump); use 3-5 for a figure with a bust. It can only sink cloth where the
#                      skin under it was cut away: skin left under the garment still shows through (poke-through gate)
#   CLOTH_MOTION=1     cloth that follows motion: stand-off eased out (and 2.8 mm closer than the shell) in the bend
#                      zones (armpit, underside of the upper arm and the torso side it rests on, crotch, inner elbow,
#                      back of the knee); skin weights smoothed over loose cloth below the waist only.
#                      CLOTH_MOTION_WEIGHTS=0 skips the weights (test switch). Check: qa/cloth_walk_check.py
# Part 7 (15 Dec), each off by default too:
#   CLOTH_CLEAN_ENDS=1 sleeve and trouser ends cut clean: the hem is found as a smooth curve round each limb end and the
#                      saw teeth past it (1-2 cm, copied from the body's faces) are cut off along it; the cut strip goes
#                      back to the body as skin (the skin scan_wear removed), set back onto the body's own radius and
#                      welded to its rim. Ends whose spread is under 6 mm are left as they are. CLOTH_ENDS_PCT (20: where
#                      in the teeth to cut), CLOTH_ENDS_REACH (0.05 m), CLOTH_ENDS_SNAP_MM (1.5), CLOTH_ENDS_SKIP=arm|leg
#                      (keep a shaped end, e.g. Ama's puff sleeve, which the cut squares off)
#   CLOTH_ARMPIT=1     armpit cloth in the walk: sleeve cloth within CLOTH_ARMPIT_CM (10) of the armpit, underside first,
#                      takes CLOTH_ARMPIT_MIX (0.35; was 0.7 in part 7) of the torso cloth's skin weights, so it moves with the torso
#                      instead of being driven into it by the swinging arm. Check: qa/cloth_walk_check.py
#                      sleeve_in_torso_cloth (the arm's own skin still enters the torso in this walk: body_arm_in_torso)
#   CLOTH_TORSO_FOLDS=1 torso folds that read at field distance: CLOTH_TORSO_FOLDS_CM (13) apart, at least 6 round the body,
#                      hanging from the chest down (CLOTH_TORSO_FOLDS_MM 32 peak, kept off the skin), with their valleys
#                      darkened in the albedo (CLOTH_TORSO_FOLDS_SHADE 0.32) so they still read where the shape is small
#                      With ARM_CLEAR motion (part 8) use it on fitted sleeves at the 0.35 default; leave it off on a
#                      loose or puffed sleeve (Ama), where it drags the sleeve into the torso cloth instead
# Part 8 (15 Dec), each off by default too:
#   CLOTH_HEM_FOLD=1   sleeve and trouser ends turned under: the edge rolls over (CLOTH_HEM_FOLD_THICK_MM 2.2, less
#                      where the skin is closer) and a turned-under strip runs CLOTH_HEM_FOLD_MM (12) back up the
#                      inside, with the edge's weights and the cloth's own hem band in UV. CLOTH_HEM_FOLD_ON (arm,leg);
#                      with CLOTH_CLEAN_ENDS, ends in CLOTH_ENDS_SKIP keep their own edge
#   CLOTH_HEM_FOLD_GATHER=1 (16 Dec, Wavecairn: Ama's sleeve hems show a dark line) also turns under the ends that
#                      CLOTH_ENDS_SKIP leaves uncut (her gathered puff sleeves): the open cuff showed its shadowed inside
#   CLOTH_TORSO_FIELD=1 (with CLOTH_TORSO_FOLDS) the torso folds as broad tone too, a valley's whole width darker and a
#                      crest's lighter (CLOTH_TORSO_FIELD_SHADE 0.30), hanging from the shoulder line: the crease line
#                      alone is gone at field size and in the texture's smaller mips
# Part 9 (15 Dec), each off by default too; all three need a belt painted in the albedo except SKIRT_FLARE:
#   CLOTH_BELT_CLEAN=1 the belt's edges as smooth curves round the body (found from the paint: a band 2.5-12 cm tall
#                      in a colour away from the cloth); within 4 cm of each edge the texels move to the right side as
#                      a share along the cloth-to-belt colour line (no fringe), off-line paint strokes capped at 0.015
#                      (the ghost teeth go), and a burnished edge (1.2 mm darker, then a light line)
#   CLOTH_BLOUSE=1     the tunic bags out over the belt: up to CLOTH_BLOUSE_MM (22) at 1.8 cm above the top edge,
#                      puckers about 7 cm apart, the lowest 1.8 cm drawn down up to 6 mm over the belt, the strap 1.5 mm
#                      proud; its shadow on the belt's top 6 mm and a crease line above it in the albedo
#   CLOTH_SKIRT_FLARE=1 the tunic's skirt below the belt (or the last CLOTH_SKIRT_FLARE_START_CM, 10, above its hem)
#                      flares to CLOTH_SKIRT_FLARE_MM (30, at most a quarter of the skirt's length) at the hem, in 8 soft
#                      godets; only the top layer's own cloth, never the trousers
# Part 10 (15 Dec), each off by default too; all three need a belt found as in part 9 and skip without one:
#   CLOTH_BELT_LEATHER=1 the belt's own texels as leather: fine grain and mottle, creases every 3.5 cm (deeper at the
#                      sides), rubbed lighter at its edges and the front, a saddle-stitch row 3 mm in from each edge;
#                      the cloth weave, fade and sweat never reach them
#   CLOTH_BUCKLE=1     a buckle of our own design, the "cairn" frame (a rounded stone-cairn outline in bronze, iron
#                      bar and prong), CLOTH_BUCKLE_DEG (8) off the centre front, with the tongue end, three holes and
#                      a keeper; skinned from the nearest belt vertex
#   CLOTH_TUNIC_LONG=1 a belted tunic's skirt cut longer: a level hem at CLOTH_TUNIC_LONG_FRAC (0.45) of the way from
#                      thigh to knee, 1.5 cm lower at the back, set CLOTH_TUNIC_LONG_CLEAR_MM (24) clear of the legs and
#                      trousers; the skirt takes CLOTH_TUNIC_LONG_LEG (0.45) of the nearest CLOTH_TUNIC_LONG_BONES
#                      (thigh) weights, from the body's thigh skin or, where none, the trousers'; with it SKIRT_FLARE may
#                      reach CLOTH_TUNIC_LONG_FLARE_MM (60). Unbelted tops and blouses keep their own cut
# Part 11 (15 Dec), each off by default:
#   CLOTH_TUNIC_HEM_LEVEL=1 (with CLOTH_TUNIC_LONG) the recut hem made level: each column scaled so its lowest hem point
#                      lands on the line, then every hem point (the scan's stepped cut) put on the line and the cloth
#                      within 4 cm following by a smooth share; the bottom band's plan smoothed (CLOTH_TUNIC_HEM_SMOOTH 6)
#                      and never inside the legs' clearance; SKIRT_FLARE then covers the whole skirt, smoothed 6 times
#   CLOTH_BUCKLE_SWAY=1 (with CLOTH_BUCKLE) the strap's free end takes up to CLOTH_BUCKLE_SWAY_MIX (0.25) of the nearest
#                      thigh's weights at its tip, the frame's foot a third of that, so both swing a little in the stride
#   (part 10 also fixes SKIRT_FLARE's tunic mask to take the thigh-weighted sides of the skirt, so part 9's flare
#   output changes slightly, up to 2 cm at the hem sides)
# The garment's design (cut, colour) is the scan's own (or the cast's); these flags only change how its cloth reads.
#   blender -b -P cloth_real.py -- W_BL.glb OUT.glb
import bpy, bmesh, sys, os, json, math, heapq
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = os.environ.get; FIT, FOLDS, BUILD, WEAR = (bool(E(k)) for k in ('CLOTH_FIT', 'CLOTH_FOLDS', 'CLOTH_BUILD', 'CLOTH_WEAR'))
LAYER, FOLDS_BIG, CHEST, MOTION = (bool(E(k)) for k in ('CLOTH_LAYER', 'CLOTH_FOLDS_BIG', 'CLOTH_CHEST_SMOOTH', 'CLOTH_MOTION'))
ENDS, ARMPIT, TFOLDS = (bool(E(k)) for k in ('CLOTH_CLEAN_ENDS', 'CLOTH_ARMPIT', 'CLOTH_TORSO_FOLDS'))
HEMF, TFIELD = bool(E('CLOTH_HEM_FOLD')), bool(E('CLOTH_TORSO_FIELD'))
BELT, BLOUSE, SFLARE = (bool(E(k)) for k in ('CLOTH_BELT_CLEAN', 'CLOTH_BLOUSE', 'CLOTH_SKIRT_FLARE'))
LEATH, BUCK, TLONG = (bool(E(k)) for k in ('CLOTH_BELT_LEATHER', 'CLOTH_BUCKLE', 'CLOTH_TUNIC_LONG'))
HLEVEL, BSWAY = (bool(E(k)) for k in ('CLOTH_TUNIC_HEM_LEVEL', 'CLOTH_BUCKLE_SWAY'))
ENDS_PCT = float(E('CLOTH_ENDS_PCT', '20')); SNAP = float(E('CLOTH_ENDS_SNAP_MM', '1.5')) / 1000; SHELL_MM = float(E('CLOTH_SHELL_MM', '4'))
LAYER_MM = float(E('CLOTH_LAYER_MM', '6')); BIG_MM = float(E('CLOTH_FOLDS_BIG_MM', '16')); CHEST_CM = float(E('CLOTH_CHEST_CM', '7'))
SHAPE = FIT or FOLDS or FOLDS_BIG or CHEST or MOTION or LAYER or TFOLDS or BLOUSE or SFLARE or TLONG
FIT_MM = float(E('CLOTH_FIT_MM', '14')); FLARE_MM = float(E('CLOTH_FLARE_MM', '8')); FOLD_MM = float(E('CLOTH_FOLDS_MM', '5'))
STITCH = E('CLOTH_STITCH', 'hand'); WEAVE = E('CLOTH_WEAVE', 'plain'); WAMT = float(E('CLOTH_WEAR_AMT', '1.0'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
gar = [o for o in ms if o.name.startswith('scan_wear') or any(m and m.name.startswith('scan_cloth') for m in o.data.materials)]
body = max((o for o in ms if o not in gar and any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices))
arm = body.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
Bn = arm.data.bones; J = lambda n: np.array((arm.matrix_world @ Bn[n].head_local)[:]) if n in Bn else None
rng = np.random.default_rng(15)
rep = {'flags': [k for k, f in (('fit', FIT), ('folds', FOLDS), ('build', BUILD), ('wear', WEAR), ('layer', LAYER), ('folds_big', FOLDS_BIG), ('chest_smooth', CHEST), ('motion', MOTION), ('clean_ends', ENDS), ('armpit', ARMPIT), ('torso_folds', TFOLDS), ('hem_fold', HEMF), ('torso_field', TFIELD and TFOLDS), ('belt_clean', BELT), ('blouse', BLOUSE), ('skirt_flare', SFLARE), ('belt_leather', LEATH), ('buckle', BUCK), ('tunic_long', TLONG), ('tunic_hem_level', HLEVEL and TLONG), ('buckle_sway', BSWAY and BUCK)) if f], 'garments': len(gar)}
if not gar or not any((FIT, FOLDS, BUILD, WEAR, LAYER, FOLDS_BIG, CHEST, MOTION, ENDS, ARMPIT, TFOLDS, HEMF, BELT, BLOUSE, SFLARE, LEATH, BUCK, TLONG)):
  print('CLOTH_REAL', OUT, json.dumps(dict(rep, skipped='no garment' if not gar else 'no flag')))
  bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO'); sys.exit(0)
# ---------------------------------------------------------------- value noise (3D, numpy) for world-scale patterns
_perm = rng.permutation(4096)
def _h(ix, iy, iz): return (_perm[(_perm[(_perm[ix & 4095] + iy) & 4095] + iz) & 4095] / 4095.0).astype(np.float32)
def vnoise(p):   # p: (n,3) in noise units -> (n,) in [0,1]
  i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); out = 0
  for dx in (0, 1):
    for dy in (0, 1):
      for dz in (0, 1):
        w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
        out = out + w * _h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
  return out
def fbm(p, o=3): return sum(vnoise(p * (2 ** k) + 17.3 * k) / (2 ** k) for k in range(o)) / sum(1 / 2 ** k for k in range(o))
# ---------------------------------------------------------------- the body frame
pel = J('pelvis'); sp3 = J('spine_03') if J('spine_03') is not None else pel + (0, 0, 0.3); nk = J('neck_01')
UP = np.array((0, 0, 1.0)); FWD = np.array((0, -1.0, 0))   # MakeHuman rest: faces -Y, T-pose
body_bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
def limb_frame(P, root, mid, end):   # along-axis coordinate from the root (m) and the axis direction, two segments
  a1 = mid - root; L1 = np.linalg.norm(a1); a1 = a1 / L1; a2 = end - mid; L2 = np.linalg.norm(a2); a2 = a2 / L2
  t1 = (P - root) @ a1; t2 = (P - mid) @ a2; seg2 = t1 > L1
  t = np.where(seg2, L1 + np.clip(t2, 0, None), t1); ax = np.where(seg2[:, None], a2, a1)
  c = np.where(seg2[:, None], mid + np.clip(t2, 0, None)[:, None] * a2, root + t1[:, None] * a1)
  return t, ax, c, L1
def around(P, c, ax, ref):   # angle round the axis, 0 toward ref (projected), and the radius
  r = P - c; r = r - (r * ax).sum(1, keepdims=True) * ax; rad = np.linalg.norm(r, axis=1) + 1e-9
  e1 = ref - (ref[None, :] * ax).sum(1, keepdims=True) * ax; e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-9; e2 = np.cross(ax, e1)
  return np.arctan2((r * e2).sum(1), (r * e1).sum(1)), rad
# ---------------------------------------------------------------- mesh helpers
def adjacency(bm):
  ed = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], np.int64); return ed
def lap(x, ed, n, it=1, lam=0.5):
  for _ in range(it):
    s = np.zeros_like(x); c = np.zeros(n)
    np.add.at(s, ed[:, 0], x[ed[:, 1]]); np.add.at(s, ed[:, 1], x[ed[:, 0]]); np.add.at(c, ed[:, 0], 1); np.add.at(c, ed[:, 1], 1)
    m = s / np.maximum(c, 1)[(...,) + (None,) * (x.ndim - 1)]; x = x + lam * (m - x)
  return x
def dijkstra(n, ed, Lw, seeds):   # seeds: {vertex: start distance}; returns distance (m), inf where unreached
  nb = [[] for _ in range(n)]
  for (a, b), l in zip(ed, Lw): nb[a].append((b, l)); nb[b].append((a, l))
  d = np.full(n, np.inf); hq = []
  for v, d0 in seeds.items():
    if d0 < d[v]: d[v] = d0; heapq.heappush(hq, (d0, v))
  while hq:
    dv, v = heapq.heappop(hq)
    if dv > d[v]: continue
    for u, l in nb[v]:
      if dv + l < d[u]: d[u] = dv + l; heapq.heappush(hq, (dv + l, u))
  return d
def iso_dist(g, ed, P, msk=None):   # surface distance (m) to the zero line of the per-vertex field g, inside msk
  n = len(g); seeds = {}
  for a, b in ed:
    if msk is not None and not (msk[a] and msk[b]): continue
    if g[a] == 0 or (g[a] > 0) != (g[b] > 0):
      L = np.linalg.norm(P[a] - P[b]); t = abs(g[a]) / max(1e-12, abs(g[a]) + abs(g[b]))
      for v, dd in ((a, t * L), (b, (1 - t) * L)): seeds[v] = min(seeds.get(v, np.inf), dd)
  if not seeds: return np.full(n, np.inf)
  Lw = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1)
  if msk is not None: Lw = np.where(msk[ed[:, 0]] & msk[ed[:, 1]], Lw, np.inf)
  return dijkstra(n, ed, Lw, seeds)
def find_belt(me, P, th, tor):
  """A belt painted into the scan's albedo: a band 2.5-12 cm tall round the waist, in a colour away from the cloth, with
  the cloth's own colour above and below it. Its edges in the paint follow the scan's faces (saw teeth 1-2 cm deep);
  here each edge is found as a smooth curve round the body: per 22.5 degree sector, the height where the share of
  belt-coloured vertices crosses one half, smoothed round. Returns None, or the curves and the three colours."""
  img = None; mt_ = me.materials[0] if len(me.materials) else None
  if mt_ is not None and mt_.node_tree is not None:
    bs = mt_.node_tree.nodes.get('Principled BSDF')
    if bs is not None and bs.inputs['Base Color'].is_linked and bs.inputs['Base Color'].links[0].from_node.type == 'TEX_IMAGE':
      img = bs.inputs['Base Color'].links[0].from_node.image
  if img is None: return {'skipped': 'no albedo image'}
  Wd, Hd = img.size; px = np.array(img.pixels[:], np.float32).reshape(Hd, Wd, 4)[..., :3]
  n = len(P); col = np.zeros((n, 3)); cnt = np.zeros(n); uvd = me.uv_layers.active.data
  for l in me.loops:
    u, v = uvd[l.index].uv; col[l.vertex_index] += px[int(np.clip(v, 0, .9999) * Hd), int(np.clip(u, 0, .9999) * Wd)]; cnt[l.vertex_index] += 1
  col /= np.maximum(cnt, 1)[:, None]
  up_ = tor & (P[:, 2] > sp3[2] - 0.05)
  if up_.sum() < 30: return {'skipped': 'no upper torso cloth'}
  cc = np.median(col[up_], 0); off = tor & (np.linalg.norm(col - cc, axis=1) > 0.12)
  zs = np.arange(pel[2] - 0.15, sp3[2] + 0.02, 0.01); fz = np.full(len(zs), np.nan)
  for i, z in enumerate(zs):
    m = tor & (np.abs(P[:, 2] - z) < 0.008)
    if m.sum() >= 6: fz[i] = off[m].mean()
  runs = []; i = 0
  while i < len(zs):
    if fz[i] > 0.5:
      j = i
      while j + 1 < len(zs) and fz[j + 1] > 0.5: j += 1
      runs.append((i, j)); i = j + 1
    else: i += 1
  best = None
  for i, j in runs:
    h = zs[j] - zs[i] + 0.01; ab = fz[j + 1:j + 7]; be = fz[max(0, i - 6):i]
    if 0.025 <= h <= 0.12 and len(ab) and len(be) and np.nanmin(ab) < 0.2 and np.nanmin(be) < 0.2:
      if best is None or abs((zs[i] + zs[j]) / 2 - pel[2] - 0.08) < abs((zs[best[0]] + zs[best[1]]) / 2 - pel[2] - 0.08): best = (i, j)
  if best is None: return {'skipped': 'no belt band', 'runs': [[round(float(zs[i]), 3), round(float(zs[j]), 3)] for i, j in runs]}
  z0, z1 = float(zs[best[0]]) - 0.005, float(zs[best[1]]) + 0.005
  NB = 16; sec = ((th + np.pi) / (2 * np.pi) * NB).astype(int) % NB; top = np.full(NB, np.nan); bot = np.full(NB, np.nan)
  for k in range(NB):
    for edge, out, zc, sg in ((top, 'top', z1, 1), (bot, 'bot', z0, -1)):
      m = tor & (sec == k) & (np.abs(P[:, 2] - zc) < 0.035)
      if m.sum() < 8: continue
      zz = np.arange(zc - 0.03, zc + 0.031, 0.003); fr = []
      for z in zz:
        mm = m & (np.abs(P[:, 2] - z) < 0.006)
        fr.append(off[mm].mean() if mm.sum() >= 2 else np.nan)
      fr = np.array(fr); ok = ~np.isnan(fr)
      if ok.sum() < 6: continue
      fr = np.interp(np.arange(len(zz)), np.flatnonzero(ok), fr[ok])
      # belt below the top edge (sg 1), above the bottom edge (sg -1): the crossing nearest the band's own edge
      cr = [q for q in range(len(zz) - 1) if (fr[q] - 0.5) * (fr[q + 1] - 0.5) <= 0 and fr[q] != fr[q + 1]]
      if cr:
        q = min(cr, key=lambda q: abs(zz[q] - zc)); edge[k] = zz[q] + (0.5 - fr[q]) / (fr[q + 1] - fr[q]) * (zz[q + 1] - zz[q])
  for e_, zc in ((top, z1), (bot, z0)):
    ok = ~np.isnan(e_)
    e_[:] = np.interp(np.arange(NB), np.flatnonzero(ok), e_[ok], period=NB) if ok.sum() >= 4 else zc
    for _ in range(3): e_[:] = (np.roll(e_, 1) + 2 * e_ + np.roll(e_, -1)) / 4
  cur = lambda e_, a: np.interp((a + np.pi) / (2 * np.pi) * NB - 0.5, np.arange(-1, NB + 1), np.r_[e_[-1], e_, e_[0]])
  bt = cur(top, th) - P[:, 2]; bb = P[:, 2] - cur(bot, th)   # >0 inside the band on both
  inb = tor & (bt > 0) & (bb > 0)
  ca = np.median(col[tor & (bt < -0.005) & (bt > -0.06) & ~off], 0) if (tor & (bt < -0.005) & (bt > -0.06) & ~off).sum() > 5 else cc
  cb = np.median(col[tor & (bb < -0.005) & (bb > -0.06) & ~off], 0) if (tor & (bb < -0.005) & (bb > -0.06) & ~off).sum() > 5 else cc
  cbelt = np.median(col[inb & off], 0) if (inb & off).sum() > 5 else np.median(col[off & (P[:, 2] > z0) & (P[:, 2] < z1)], 0)
  return {'top': top, 'bot': bot, 'cur': cur, 'bt': bt, 'bb': bb, 'belt': cbelt, 'above': ca, 'below': cb, 'col': col,
          'z': [round(z0, 3), round(z1, 3)], 'top_cm_spread': round(float(top.max() - top.min()) * 100, 1)}
def split_layer(me, Mw, names):
  """CLOTH_LAYER: cut a tunic loose from the trousers it was printed onto. scan_wear makes one shell for the whole
  outfit, so the tunic's hem is only a colour line on a leg tube. Read the albedo under each vertex, find the trouser
  colour (shins) and the top colour (chest), grow the trousers from the shins over trouser-coloured cloth, and split
  the shell along the line where they meet. The tunic side is pushed out (2 mm, more toward the hem) so its hem stands
  free of the trousers; a 5 cm strip of trouser cloth continues up under it (the underlap), so no hole shows where the
  hem lifts. Returns per-vertex layer (0 trousers, 1 tunic, 2 underlap), the hem vertices and the colours."""
  img = None; mt = me.materials[0] if len(me.materials) else None
  if mt is not None and mt.node_tree is not None:
    bs = mt.node_tree.nodes.get('Principled BSDF')
    if bs is not None and bs.inputs['Base Color'].is_linked:
      fn = bs.inputs['Base Color'].links[0].from_node
      if fn.type == 'TEX_IMAGE': img = fn.image
  if img is None: return {'skipped': 'no albedo image'}
  Wd, Hd = img.size; px = np.array(img.pixels[:], np.float32).reshape(Hd, Wd, 4)[..., :3]
  bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
  uvl = bm.loops.layers.uv.active; nv = len(bm.verts)
  C = np.zeros((nv, 3)); cn = np.zeros(nv)
  for f in bm.faces:
    for l in f.loops:
      u, v = l[uvl].uv; C[l.vert.index] += px[int(np.clip(v * Hd, 0, Hd - 1)), int(np.clip(u * Wd, 0, Wd - 1))]; cn[l.vert.index] += 1
  C /= np.maximum(cn, 1)[:, None]
  wv = {}
  for v in me.vertices:
    for gg in v.groups: wv.setdefault(names[gg.group], np.zeros(nv))[v.index] = gg.weight
  ws = lambda pre: sum((w for k, w in wv.items() if k.startswith(pre)), np.zeros(nv))
  Pz = np.array([(Mw @ v.co)[2] for v in bm.verts])
  chest = (ws(('spine_02', 'spine_03')) > 0.5) & (Pz > pel[2] + 0.12)
  shin = (ws(('thigh', 'calf')) > 0.5) & (Pz < pel[2] - 0.15)
  if chest.sum() < 20 or shin.sum() < 20: bm.free(); return {'skipped': 'no chest or leg cloth'}
  ct = np.median(C[chest], 0); cl = np.median(C[shin], 0); dist = float(np.linalg.norm(ct - cl))
  if dist < 0.08: bm.free(); return {'skipped': 'top and legs one colour (%.2f)' % dist}
  ed_ = adjacency(bm); trl = lap((np.linalg.norm(C - cl, axis=1) < (0.4 * dist if E('CLOTH_LAYER_NEAR', '1') == '0' else np.linalg.norm(C - ct, axis=1))).astype(float), ed_, nv, 2, 0.5)   # 16 Dec: nearer of the two colours (faded denim failed the 0.4 x gap test, the cut ran down to the crotch)
  ftr = np.array([np.mean([trl[v.index] for v in f.verts]) > 0.5 for f in bm.faces])
  # trousers = trouser-coloured cloth connected to the shins (a sash or a band of the same dye higher up stays tunic)
  R = np.zeros(len(bm.faces), bool); st = [f.index for f in bm.faces if ftr[f.index] and any(shin[v.index] for v in f.verts)]
  for i in st: R[i] = True
  while st:
    f = bm.faces[st.pop()]
    for e in f.edges:
      for g2 in e.link_faces:
        if not R[g2.index] and ftr[g2.index]: R[g2.index] = True; st.append(g2.index)
  hem = [e for e in bm.edges if len(e.link_faces) == 2 and R[e.link_faces[0].index] != R[e.link_faces[1].index]]
  if len(hem) < 12: bm.free(); return {'skipped': 'no hem line (%d edges)' % len(hem)}
  # The colour line is only as fine as the faces it was painted on (a saw edge 2-3 cm deep), and a hem cut along it
  # reads torn. A tailor's hem is a clean line: its height round the body is the colour line's median per 10 deg,
  # smoothed; the faces within 6 cm of it are re-cut to that line, and the cut vertices are set on it.
  Hp = np.array([(Mw @ v.co)[:] for e in hem for v in e.verts]); nbin = 36
  thb = lambda Q: np.floor((np.arctan2(Q[:, 0], -(Q[:, 1] - pel[1])) + np.pi) / (2 * np.pi) * nbin).astype(int) % nbin
  hb = np.full(nbin, np.nan); tq = thb(Hp)
  for b_ in range(nbin):
    if (tq == b_).any(): hb[b_] = np.median(Hp[tq == b_, 2])
  ok_ = ~np.isnan(hb)
  if ok_.sum() >= 6:
    xs = np.arange(nbin); hb = np.interp(xs, np.r_[xs[ok_] - nbin, xs[ok_], xs[ok_] + nbin], np.r_[hb[ok_], hb[ok_], hb[ok_]])
    for _ in range(3): hb = (np.roll(hb, 1) + 2 * hb + np.roll(hb, -1)) / 4
    def hline(Q):   # continuous in angle (a per-bin step would print a notch every 10 deg)
      a_ = (np.arctan2(Q[:, 0], -(Q[:, 1] - pel[1])) + np.pi) / (2 * np.pi) * nbin - 0.5
      i_ = np.floor(a_).astype(int); t_ = a_ - i_; return hb[i_ % nbin] * (1 - t_) + hb[(i_ + 1) % nbin] * t_
    # cut the shell along the line itself (split each crossing edge where it crosses, join the cuts across each face),
    # so the hem is as clean as the line, not a staircase of faces
    fv = lambda v: (lambda q: q[2] - float(hline(q[None])[0]))(np.array((Mw @ v.co)[:]))
    fval = {v: fv(v) for v in bm.verts}
    for v, x in fval.items():
      if abs(x) < 1e-5: fval[v] = 1e-5
    cross = [e for e in bm.edges if fval[e.verts[0]] * fval[e.verts[1]] < 0 and abs(fval[e.verts[0]]) < 0.06 and abs(fval[e.verts[1]]) < 0.06]
    newv = []
    for e in cross:
      a_, b_ = e.verts; t_ = fval[a_] / (fval[a_] - fval[b_])
      ne_, nv_ = bmesh.utils.edge_split(e, a_, t_); fval[nv_] = 0.0; newv.append(nv_)
    if newv: bmesh.ops.connect_verts(bm, verts=newv)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update()
    nv = len(bm.verts); shin = np.r_[shin, np.zeros(nv - len(shin), bool)]
    for v in bm.verts:
      if v not in fval: fval[v] = fv(v)
    # faces: below the line (within 6 cm of it) are trousers, above it tunic; away from the line, the colour decides
    Rold = np.zeros(len(bm.faces), bool)
    Fc = np.array([(Mw @ f.calc_center_median())[:] for f in bm.faces]); fz = Fc[:, 2] - hline(Fc)
    trv = np.r_[trl, np.zeros(nv - len(trl))]
    for f in bm.faces: Rold[f.index] = np.mean([trv[v.index] for v in f.verts if v.index < len(trl)] or [0]) > 0.5
    R2 = np.where(np.abs(fz) < 0.06, fz < 0, Rold)
    R3 = np.zeros_like(R2); st = [f.index for f in bm.faces if R2[f.index] and any(shin[v.index] for v in f.verts)]
    for i in st: R3[i] = True
    while st:
      f = bm.faces[st.pop()]
      for e in f.edges:
        for g2 in e.link_faces:
          if not R3[g2.index] and R2[g2.index]: R3[g2.index] = True; st.append(g2.index)
    hem2 = [e for e in bm.edges if len(e.link_faces) == 2 and R3[e.link_faces[0].index] != R3[e.link_faces[1].index]]
    if len(hem2) >= 12: R, hem = R3, hem2
    else: R = np.array([Rold[f.index] for f in bm.faces]); hem = [e for e in bm.edges if len(e.link_faces) == 2 and R[e.link_faces[0].index] != R[e.link_faces[1].index]]
  hz = np.median([(Mw @ e.verts[0].co)[2] for e in hem])
  if not (pel[2] - 0.55 < hz < pel[2] + 0.15): bm.free(); return {'skipped': 'hem at %.2f m is not a tunic hem' % hz}
  Tf = [f for f in bm.faces if not R[f.index]]; Rf = [f for f in bm.faces if R[f.index]]
  hem_keys = {tuple(np.round(np.array(v.co[:]) * 1e6).astype(np.int64)) for e in hem for v in e.verts}
  bmesh.ops.split_edges(bm, edges=hem)
  key = lambda v: tuple(np.round(np.array(v.co[:]) * 1e6).astype(np.int64))
  tv = {v for f in Tf for v in f.verts}; rv = {v for f in Rf for v in f.verts}
  t_hem = [v for v in tv if key(v) in hem_keys]; r_by = {key(v): v for v in rv if key(v) in hem_keys}
  # distance up the tunic from its hem
  bm.verts.index_update(); n2 = len(bm.verts); ed2 = adjacency(bm); Pw = np.array([(Mw @ v.co)[:] for v in bm.verts])
  d_t = dijkstra(n2, ed2, np.linalg.norm(Pw[ed2[:, 0]] - Pw[ed2[:, 1]], axis=1), {v.index: 0.0 for v in t_hem})
  # underlap: the trousers go on up under the tunic for 5 cm
  strip = [f for f in Tf if all(d_t[v.index] < 0.05 for v in f.verts)]
  dup = bmesh.ops.duplicate(bm, geom=strip); vmap = dup['vert_map']; ufaces = [x for x in dup['geom'] if isinstance(x, bmesh.types.BMFace)]
  # the underlap shows the trousers' cloth at the hem: one trouser UV (front of the hem), which the paint pass shades
  front = min(r_by.values(), key=lambda v: (Mw @ v.co)[1]); uv0 = None
  if front.link_faces:   # the centre of a trouser face at the hem, inside its UV island (an edge texel bleeds)
    f0 = front.link_faces[0]; uv0 = Vector(np.mean([l[uvl].uv[:] for l in f0.loops], 0))
  if uv0 is not None:
    for f in ufaces:
      for l in f.loops: l[uvl].uv = uv0
  tm = {}
  for v in t_hem:
    dv = vmap.get(v); rvv = r_by.get(key(v))
    if dv is not None and rvv is not None: tm[dv] = rvv
  uverts = {v for f in ufaces for v in f.verts} - set(tm)
  bmesh.ops.weld_verts(bm, targetmap=tm)
  # push the tunic out: 2 mm on the body, LAYER_MM more at the hem, so the hem hangs clear of the trousers
  bm.verts.index_update(); bm.normal_update(); M3 = Mw.to_3x3(); Mi = Mw.inverted()
  for v in tv:
    d = d_t[v.index] if v.index < len(d_t) else 0.1
    o = 0.002 + (LAYER_MM / 1000) * float(np.clip(1 - d / 0.10, 0, 1)) ** 1.5
    nw = (M3 @ v.normal).normalized(); pw_ = Mw @ v.co; rad_ = Vector((pw_.x - pel[0], pw_.y - pel[1], 0))
    if nw.dot(rad_) < 0: nw = -nw   # 16 Dec: shell winding can face in (Ama): the tunic was pushed INSIDE its underlap
    v.co = Mi @ (pw_ + nw * o)
  bm.verts.index_update(); lay = np.zeros(len(bm.verts), np.int8)
  for v in tv: lay[v.index] = 1
  for v in uverts:
    if v.is_valid: lay[v.index] = 2
  hem_idx = np.array(sorted({v.index for v in t_hem} | {v.index for v in r_by.values() if v.is_valid}), np.int64)
  bm.to_mesh(me); bm.free(); me.update()
  return {'lay': lay, 'hem': hem_idx, 'ct': ct, 'cl': cl, 'hem_edges': len(hem), 'hem_z': round(float(hz), 3),
          'underlap_faces': len(ufaces), 'colour_gap': round(dist, 3)}
def clean_ends(g, me, Mw, names):
  """CLOTH_CLEAN_ENDS: scan_wear's sleeve and trouser ends follow the body faces it copied, so a cuff can end in a saw
  edge 1-4 cm deep. Per limb end, the hem line is found as a smooth curve round the limb (the median of the edge in
  15 degree sectors, smoothed), so a hem that curves or drops at the heel keeps its shape and only the teeth go. The
  cloth is cut along that curve, set back to the CLOTH_ENDS_PCT (20) percentile of the teeth (faces it crosses are
  split); ends whose 10-90 spread about the curve is under 6 mm are left alone. The teeth cut off go back
  to the body as skin: scan_wear removed the skin under the cloth, so the strip, set back onto the skin with the
  body's material and the same UVs and weights, is the skin that was there. Its set-back is read off the body's own
  rim next to it (the edge of the hole scan_wear cut), so loose cloth does not leave a skin flap standing off the arm,
  and its rim is welded to the body's rim."""
  global body_bvh
  bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.verts.index_update()
  nv = len(bm.verts); P = np.array([(Mw @ v.co)[:] for v in bm.verts]); uvl = bm.loops.layers.uv.active
  dl = bm.verts.layers.deform.active
  wv = {}
  for v in me.vertices:
    for gg in v.groups: wv.setdefault(names[gg.group], np.zeros(nv))[v.index] = gg.weight
  ws = lambda pre: sum((w for k, w in wv.items() if k.startswith(pre)), np.zeros(nv))
  armw = ws(('upperarm', 'lowerarm', 'hand')); legw = ws(('thigh', 'calf', 'foot')); torw = np.clip(1 - armw - legw, 0, 1)
  side = np.where(P[:, 0] >= 0, 'l', 'r')
  bnd = np.array([v.is_boundary for v in bm.verts]); out = []; drop = set(); V0 = list(bm.verts); fval_all = set()
  NB = 24; REACH = float(E('CLOTH_ENDS_REACH', '0.05')); vlimb = {}; LI = []
  Mb = body.matrix_world; BW = np.array([(Mb @ v.co)[:] for v in body.data.vertices]); bnames = [vg.name for vg in body.vertex_groups]
  bwv = {}
  for v in body.data.vertices:
    for gg in v.groups: bwv.setdefault(bnames[gg.group], np.zeros(len(BW)))[v.index] = gg.weight
  for kind, (a_, b_, c_), msk in (('arm', ('upperarm_', 'lowerarm_', 'hand_'), (armw > torw) & (armw >= legw)),
                                  ('leg', ('thigh_', 'calf_', 'foot_'), (legw > torw) & (legw > armw))):
    for sd in 'lr':
      m = msk & (side == sd)
      if m.sum() < 30 or J(a_ + sd) is None or J(c_ + sd) is None: continue
      if kind in E('CLOTH_ENDS_SKIP', '').split(','): out.append({'end': kind + '_' + sd, 'skipped': 'CLOTH_ENDS_SKIP'}); continue
      t, ax, _, _ = limb_frame(P, J(a_ + sd), J(b_ + sd), J(c_ + sd))
      # the free end only: boundary within REACH (5 cm) of the farthest cloth, so seam slits up the limb stay out
      far = m & bnd & (t > np.percentile(t[m], 99.5) - REACH)
      if far.sum() < 8: continue
      Q = P[far]; q0 = Q.mean(0); axm = ax[far].mean(0); axm /= np.linalg.norm(axm)
      u = np.cross(axm, UP if abs(axm[2]) < 0.9 else FWD); u /= np.linalg.norm(u); w_ = np.cross(axm, u)
      s = (P - q0) @ axm; ang = np.arctan2((P - q0) @ w_, (P - q0) @ u)
      bi = ((ang[far] + np.pi) / (2 * np.pi) * NB).astype(int) % NB; sb = s[far]; cb = np.full(NB, np.nan)
      for k in range(NB):
        if (bi == k).any(): cb[k] = np.median(sb[bi == k])
      ok = ~np.isnan(cb)
      if ok.sum() < NB // 3: out.append({'end': kind + '_' + sd, 'skipped': 'end not round'}); continue
      xs = np.arange(NB); cb = np.interp(xs, xs[ok], cb[ok], period=NB)
      for _ in range(2): cb = (np.roll(cb, 1) + 2 * cb + np.roll(cb, -1)) / 4
      cur = lambda a: np.interp((a + np.pi) / (2 * np.pi) * NB - 0.5, np.arange(-1, NB + 1), np.r_[cb[-1], cb, cb[0]])
      # teeth are the spread about the hem's own curve; a lone notch (an open seam slit) is too few points to move
      # the 10-90 spread, so it is left as it is and the hem is not cut back to it
      res = sb - cur(ang[far]); dep = float(np.percentile(res, 90) - np.percentile(res, 10)); q = float(np.percentile(res, ENDS_PCT))
      rec = {'end': kind + '_' + sd, 'saw_mm': round(dep * 1000, 1), 'trim_mm_p95': round(float(np.percentile(res, 95) - q) * 1000, 1)}
      if dep < 0.006: rec['skipped'] = 'already clean'; out.append(rec); continue
      fval = {}; newv = []; Mi_ = Mw.inverted(); ax_l = (Mi_.to_3x3() @ Vector(axm))
      for i in np.flatnonzero(m & (t > np.percentile(t[m], 99.5) - REACH - 0.03)):
        x = float(s[i] - cur(ang[i]) - q)
        # a vertex within SNAP of the cut line moves onto it, so the split never leaves a sliver face
        if abs(x) < SNAP: V0[i].co = V0[i].co - ax_l * x; fval[V0[i]] = 0.0; newv.append(V0[i])
        else: fval[V0[i]] = x
      cross = [e for e in bm.edges if e.verts[0] in fval and e.verts[1] in fval and fval[e.verts[0]] * fval[e.verts[1]] < 0]
      for e in cross:
        a0, b0 = e.verts; tt = fval[a0] / (fval[a0] - fval[b0]); ne_, nv_ = bmesh.utils.edge_split(e, a0, tt); fval[nv_] = 0.0; newv.append(nv_)
      if newv: bmesh.ops.connect_verts(bm, verts=newv)
      nd = 0
      for f in bm.faces:
        if all(v in fval for v in f.verts) and np.mean([fval[v] for v in f.verts]) > 0: drop.add(f); nd += 1
      rec['cut_edges'] = len(cross); rec['faces_cut'] = nd; out.append(rec); fval_all.update(v for v, x in fval.items() if x == 0.0)
      # the skin's radius round the limb, per sector, from the body's own skin just past this end (the wrist side of
      # a cuff, the ankle side of a trouser end): the strip is laid at that radius, never further out than the cloth
      jj = (J(a_ + sd), J(b_ + sd), J(c_ + sd)); bl = sum((w for k_, w in bwv.items() if k_.startswith((a_ + sd, b_ + sd, c_ + sd))), np.zeros(len(BW)))
      tb_, axb, cb_, _ = limb_frame(BW, *jj); te = float(np.percentile(t[m], 99.5))
      near = (bl > 0.5) & (tb_ > te - 0.03) & (tb_ < te + 0.06) & (((BW - cb_) * axb).sum(1) < 0.08)
      rsk = np.full(NB, np.nan)
      if near.sum() >= 12:
        Rv = BW[near] - cb_[near]; Rv -= (Rv * axb[near]).sum(1)[:, None] * axb[near]; rr = np.linalg.norm(Rv, axis=1)
        ab = ((np.arctan2(Rv @ w_, Rv @ u) + np.pi) / (2 * np.pi) * NB).astype(int) % NB
        for k in range(NB):
          if (ab == k).sum() >= 2: rsk[k] = np.median(rr[ab == k])
      if (~np.isnan(rsk)).sum() >= NB // 3:
        okr = ~np.isnan(rsk); rsk = np.interp(xs, xs[okr], rsk[okr], period=NB)
      else: rsk = None
      LI.append((jj, u, w_, rsk)); li = len(LI) - 1
      for f in bm.faces:
        if f in drop:
          for v in f.verts: vlimb.setdefault(v, li)
  if not drop: bm.free(); return {'ends': out, 'patch_faces': 0}
  # ---- the strip back on the skin, as part of the body
  bm.normal_update(); M3 = Mw.to_3x3(); Mbi = Mb.inverted()
  pv = sorted({v for f in drop for v in f.verts}, key=lambda v: v.index)
  PW = np.array([(Mw @ v.co)[:] for v in pv]); NW = np.array([(M3 @ v.normal).normalized()[:] for v in pv])
  off = -NW * SHELL_MM / 1000   # straight in by the shell gap, then down onto the skin's radius where it is known
  for i, v in enumerate(pv):
    li = vlimb.get(v)
    if li is None or LI[li][3] is None: continue
    jj, u, w_, rsk = LI[li]; t_, ax_, c_, _ = limb_frame(PW[i:i + 1], *jj); Rv = PW[i] - c_[0]; Rv -= (Rv @ ax_[0]) * ax_[0]; r = np.linalg.norm(Rv)
    if r < 1e-4: continue
    a = np.arctan2(Rv @ w_, Rv @ u); rs = float(np.interp((a + np.pi) / (2 * np.pi) * NB - 0.5, np.arange(-1, NB + 1), np.r_[rsk[-1], rsk, rsk[0]]))
    rn = min(r - SHELL_MM / 1000, rs); off[i] = Rv / r * (rn - r)
  # outer rim of the strip (the garment's old boundary, not the new cut line) snaps onto the body's rim when close
  kept = set(bm.faces) - drop
  isout = np.array([v.is_boundary and not any(f in kept for f in v.link_faces) for v in pv])
  bb = bmesh.new(); bb.from_mesh(body.data); RE = [e for e in bb.edges if e.is_boundary]
  if RE and isout.any():
    S0 = np.array([(Mb @ e.verts[0].co)[:] for e in RE]); S1 = np.array([(Mb @ e.verts[1].co)[:] for e in RE]); d = S1 - S0; L2 = np.maximum((d * d).sum(1), 1e-12)
    for i in np.flatnonzero(isout):
      x = PW[i] + off[i]; tt = np.clip(((x - S0) * d).sum(1) / L2, 0, 1); C = S0 + tt[:, None] * d; dd = np.linalg.norm(C - x, axis=1); j = int(dd.argmin())
      if dd[j] < 0.008: off[i] = C[j] - PW[i]
  bb.free()
  # even out the set-back over the strip (rim points that found the body's rim stay put), then any strip face that
  # would face the other way than the cloth it came from falls back to the plain shell set-back
  pidx = {v: i for i, v in enumerate(pv)}; fixed = np.zeros(len(pv), bool)
  if RE: fixed[np.flatnonzero(isout)] = True
  nb_ = [[pidx[e.other_vert(v)] for e in v.link_edges if e.other_vert(v) in pidx and any(f in drop for f in e.link_faces)] for v in pv]
  for _ in range(4):
    off = np.array([off[i] if fixed[i] or not nb_[i] else 0.5 * off[i] + 0.5 * off[nb_[i]].mean(0) for i in range(len(pv))])
  dl_ = list(drop); fi_ = {f: j for j, f in enumerate(dl_)}
  fnb = [[fi_[g_] for e in f.edges for g_ in e.link_faces if g_ is not f and g_ in fi_] for f in dl_]
  for it in range(4):
    X = PW + off; FN = np.zeros((len(dl_), 3)); bad = set()
    for j, f in enumerate(dl_):
      ii = [pidx[v] for v in f.verts]
      n0 = np.cross(PW[ii[1]] - PW[ii[0]], PW[ii[-1]] - PW[ii[0]]); n1 = np.cross(X[ii[1]] - X[ii[0]], X[ii[-1]] - X[ii[0]])
      FN[j] = n1 / max(np.linalg.norm(n1), 1e-12)
      if n0 @ n1 <= 0: bad.update(ii)
    for j, f in enumerate(dl_):   # a fold against its neighbours in the strip counts too
      if fnb[j] and float(np.mean(FN[fnb[j]] @ FN[j])) < -0.1: bad.update(pidx[v] for v in f.verts)
    if not bad: break
    for i in bad: off[i] = -NW[i] * SHELL_MM / 1000 if it < 2 else off[i] * 0.5 - NW[i] * SHELL_MM / 2000
  pb = bmesh.new(); vm = {}; buv = body.data.uv_layers.active.name if body.data.uv_layers.active else 'UVMap'
  pdl = pb.verts.layers.deform.new(); puv = pb.loops.layers.uv.new(buv)
  for i, v in enumerate(pv):
    nvx = pb.verts.new(Mbi @ Vector(PW[i] + off[i]))
    if dl is not None:
      for gi, wt in v[dl].items(): nvx[pdl][gi] = wt
    vm[v] = nvx
  for f in drop:
    try: nf = pb.faces.new([vm[v] for v in f.verts])
    except ValueError: continue
    for l0, l1 in zip(f.loops, nf.loops): l1[puv].uv = l0[uvl].uv
  rim_set = int(isout.sum()); sb_mm = float(np.percentile(np.linalg.norm(off, axis=1), 95) * 1000)
  # points closer than SNAP on either side of the cut merge, so neither the cloth's new edge nor the strip keeps slivers
  sl = SNAP / float(np.mean(Mw.to_scale()))
  bmesh.ops.remove_doubles(pb, verts=pb.verts[:], dist=sl); bmesh.ops.dissolve_degenerate(pb, edges=pb.edges[:], dist=sl * 0.1)
  bmesh.ops.delete(bm, geom=list(drop), context='FACES')
  cv = [v for v in bm.verts if v.is_boundary and v.index >= 0 and v in fval_all]
  if cv: bmesh.ops.remove_doubles(bm, verts=cv, dist=sl)
  bmesh.ops.dissolve_degenerate(bm, edges=[e for e in bm.edges if any(v in fval_all for v in e.verts)], dist=sl * 0.1)
  bm.to_mesh(me); bm.free(); me.update()
  pm = bpy.data.meshes.new('skin_patch'); pb.to_mesh(pm); pb.free()
  for mt in body.data.materials: pm.materials.append(mt)
  si = next((i for i, mt in enumerate(body.data.materials) if mt and mt.name.lower().startswith('skin')), 0)
  for p in pm.polygons: p.material_index = si
  po = bpy.data.objects.new('skin_patch', pm); bpy.context.scene.collection.objects.link(po); po.matrix_world = Mb.copy()
  for nm in [vg.name for vg in g.vertex_groups]: po.vertex_groups.new(name=nm)   # same order: deform indices carry over
  nf_ = len(pm.polygons); nb0 = len(body.data.vertices)
  with bpy.context.temp_override(active_object=body, selected_editable_objects=[body, po], object=body):
    bpy.ops.object.join()
  # weld: rim points that landed on a body rim vertex become that vertex (one normal across the join)
  bb = bmesh.new(); bb.from_mesh(body.data); bb.verts.ensure_lookup_table()
  rv = [v for v in bb.verts if v.is_boundary]
  pr = [v for v in rv if v.index >= nb0]; br = [v for v in rv if v.index < nb0]; welded = 0
  if pr and br:
    BP = np.array([v.co[:] for v in br]); tm = {}
    for v in pr:
      d = np.linalg.norm(BP - np.array(v.co[:]), axis=1); j = int(d.argmin())
      if d[j] < 2e-4 and br[j] not in tm.values(): tm[v] = br[j]; welded += 1
    if tm: bmesh.ops.weld_verts(bb, targetmap=tm)
  bb.to_mesh(body.data); bb.free(); body.data.update()
  body_bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
  return {'ends': out, 'patch_faces': nf_, 'patch_rim_verts': rim_set, 'rim_welded': welded, 'setback_mm_p95': round(sb_mm, 1)}
tot = {'verts': 0, 'faces': 0, 'threads': 0}
for g in gar:
  me = g.data; Mw = g.matrix_world; Mi = Mw.inverted(); names = [vg.name for vg in g.vertex_groups]
  # ---- density: folds need edges of about 6 mm; subdivide (UVs and skin weights interpolate)
  bm = bmesh.new(); bm.from_mesh(me)
  # glTF splits vertices at UV seams: weld them, or every seam is a false hem and a crack for the smoothing
  nv0 = len(bm.verts); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); rep['welded_verts'] = nv0 - len(bm.verts)
  el = np.mean([e.calc_length() for e in bm.edges]) * float(np.mean(Mw.to_scale()))
  cuts = int(np.clip(round(el / 0.0058) - 1, 0, 2)) if (FOLDS or FIT or FOLDS_BIG or LAYER or TFOLDS) else 0
  while cuts and len(bm.faces) * (cuts + 1) ** 2 > 60000: cuts -= 1   # keep a game-ready budget
  if cuts: bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
  bm.to_mesh(me); bm.free(); me.update(); rep['subdiv_cuts'] = cuts; rep['edge_mm_before'] = round(el * 1000, 1)
  if ENDS: rep['clean_ends'] = clean_ends(g, me, Mw, names)
  LY = split_layer(me, Mw, names) if LAYER else {}
  if LAYER: rep['layer'] = {k: v for k, v in LY.items() if k not in ('lay', 'hem', 'ct', 'cl')}
  n = len(me.vertices); P = np.array([(Mw @ v.co)[:] for v in me.vertices]); N = np.array([(Mw.to_3x3() @ v.normal).normalized()[:] for v in me.vertices])
  bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); ed = adjacency(bm)
  # connected pieces (a split tunic is its own piece): hem scores and the hang only look within a piece
  comp = np.arange(n)
  def _f(i):
    while comp[i] != i: comp[i] = comp[comp[i]]; i = comp[i]
    return i
  for a_, b_ in ed:
    ra, rb = _f(a_), _f(b_)
    if ra != rb: comp[max(ra, rb)] = min(ra, rb)
  comp = np.array([_f(i) for i in range(n)])
  lay = LY['lay'] if 'lay' in LY else np.zeros(n, np.int8)
  W_ = {}
  for v in me.vertices:
    for gg in v.groups: W_.setdefault(names[gg.group], np.zeros(n))[v.index] = gg.weight
  wsum = lambda f: sum((w for k, w in W_.items() if f(k)), np.zeros(n))
  armw = wsum(lambda k: k.startswith(('upperarm', 'lowerarm', 'hand'))); legw = wsum(lambda k: k.startswith(('thigh', 'calf', 'foot')))
  torw = np.clip(1 - armw - legw, 0, 1); side = np.where(P[:, 0] >= 0, 'l', 'r')
  # ---- per-vertex frame: along (m from the support end toward the free end), axis, angle round the axis, radius
  along = np.zeros(n); AX = np.tile(UP, (n, 1)); th = np.zeros(n); rad = np.zeros(n); joint_t = {}
  zt = pel[2] + (sp3[2] - pel[2]) * 0.8   # the torso hangs from the chest and shoulders
  tor = (torw >= armw) & (torw >= legw); along[tor] = zt - P[tor, 2]
  c_t = np.stack([np.zeros(tor.sum()), np.full(tor.sum(), pel[1]), P[tor, 2]], 1); th[tor], rad[tor] = around(P[tor], c_t, np.tile(UP, (tor.sum(), 1)), FWD)
  for sd in 'lr':
    for kind, (a_, b_, c_), msk_ in (('arm', ('upperarm_', 'lowerarm_', 'hand_'), (armw > torw) & (armw >= legw)), ('leg', ('thigh_', 'calf_', 'foot_'), (legw > torw) & (legw > armw))):
      m = msk_ & (side == sd)
      if not m.any() or J(a_ + sd) is None: continue
      t, ax, c, L1 = limb_frame(P[m], J(a_ + sd), J(b_ + sd), J(c_ + sd)); along[m] = t; AX[m] = ax
      th[m], rad[m] = around(P[m], c, ax, FWD if kind == 'leg' else -UP); joint_t[(kind, sd)] = L1
  region = np.where(tor, 0, np.where(armw > legw, 1, 2))
  BT = find_belt(me, P, th, region == 0) if (BELT or BLOUSE or SFLARE or LEATH or BUCK or TLONG) else None
  if BT is not None: rep.setdefault('belt', []).append({k: (v if not isinstance(v, np.ndarray) else None) for k, v in BT.items() if k in ('skipped', 'runs', 'z', 'top_cm_spread')} | ({'colour': [round(float(x), 3) for x in BT['belt']]} if 'belt' in BT else {}))
  hasB = BT is not None and 'top' in BT
  bt_v = BT['bt'] if hasB else np.full(n, 9.0); bb_v = BT['bb'] if hasB else np.full(n, 9.0)
  # ---- TUNIC_LONG: a belted tunic cut longer, its skirt running from the belt to CLOTH_TUNIC_LONG_FRAC (0.45) of the
  # way from the hip joint to the knee (mid-thigh), so the flare below has room to read at field size. Only a belted
  # tunic cut loose from its legwear (CLOTH_LAYER): an unbelted top or a blouse over shorts keeps its own cut. The
  # skirt is stretched down from the belt (the hem keeps its own line; UVs stay, the scan's plain dye stretches, the
  # weave and wear are laid on at world scale after this) and set out round the hips and both thighs: per 1 cm of
  # height, the convex outline of the body and the legwear, plus CLOTH_TUNIC_LONG_CLEAR_MM (16), so it hangs across
  # the gap between the legs instead of into it. Later, the skirt takes thigh weights by depth (see below).
  tl_m = np.zeros(n, bool); tl_s = np.zeros(n)
  if TLONG:
    tun_ = (lay == 1) & (region != 1)   # the skirt at the hips is weighted to the thighs, so not region 0 alone
    if 'lay' not in LY or not tun_.any(): rep['tunic_long'] = {'skipped': 'no tunic cut loose from its legwear (needs CLOTH_LAYER)'}
    elif not hasB: rep['tunic_long'] = {'skipped': 'no belt: an unbelted top or a blouse keeps its own cut'}
    else:
      zb_ = BT['cur'](BT['bot'], th); hz_ = np.array([P[i, 2] for i in LY['hem'] if i < n and tun_[i]])
      tl_m = tun_ & (P[:, 2] < zb_ - 0.003)
      th_j = J('thigh_l'); kn_j = J('calf_l')
      if th_j is None or kn_j is None or len(hz_) < 10 or tl_m.sum() < 20: rep['tunic_long'] = {'skipped': 'no hem or legs to measure'}; tl_m[:] = False
      else:
        zh_old = float(np.median(hz_)); z_new = th_j[2] - float(E('CLOTH_TUNIC_LONG_FRAC', '0.45')) * (th_j[2] - kn_j[2])
        L_old = float(np.median(zb_[tl_m])) - zh_old; L_new = float(np.median(zb_[tl_m])) - z_new
        if L_new < L_old + 0.06: rep['tunic_long'] = {'skipped': 'already near that length', 'hem_z': round(zh_old, 3)}; tl_m[:] = False
        else:
          k_ = L_new / max(L_old, 0.02)
          # the scan's hem wanders (a point at the front, teeth where its paint followed the faces); the new hem is cut
          # level, 1.5 cm lower at the back: each point keeps its share of the way from belt to the old hem's smooth
          # line, and points past that line (the teeth) are folded back to within 15 % of their overshoot
          hi_ = np.array([i for i in LY['hem'] if i < n and tun_[i]]); NBh = 24
          sh_ = ((th[hi_] + np.pi) / (2 * np.pi) * NBh).astype(int) % NBh; zhs = np.full(NBh, np.nan)
          for kk in range(NBh):
            if (sh_ == kk).sum() >= 2: zhs[kk] = np.percentile(P[hi_[sh_ == kk], 2], 70)
          okh = ~np.isnan(zhs); zhs = np.interp(np.arange(NBh), np.flatnonzero(okh), zhs[okh], period=NBh)
          for _ in range(4): zhs = 0.25 * np.roll(zhs, 1) + 0.5 * zhs + 0.25 * np.roll(zhs, -1)
          zhv_ = np.interp((th + np.pi) / (2 * np.pi) * NBh - 0.5, np.arange(-1, NBh + 1), np.r_[zhs[-1], zhs, zhs[0]])
          u_ = (zb_ - P[:, 2]) / np.maximum(zb_ - zhv_, 0.02); u_ = np.where(u_ > 1, 1 + 0.15 * (u_ - 1), u_)
          if HLEVEL:
            # the scan's hem line wanders a few cm (it follows the faces where the tunic was cut from its trousers);
            # stretched with the skirt those become notches and teeth. Take the hem's share u per 2 deg (its lowest),
            # then scale each column so its hem lands on the level line, fading out by halfway up the skirt
            NHb = 180; bh_ = ((th[hi_] + np.pi) / (2 * np.pi) * NHb).astype(int) % NHb; uhb = np.full(NHb, np.nan)
            for kk in np.unique(bh_): uhb[kk] = u_[hi_[bh_ == kk]].max()
            okb = ~np.isnan(uhb); uhb = np.interp(np.arange(NHb), np.flatnonzero(okb), uhb[okb], period=NHb)
            uh0 = uhb.copy()
            for _ in range(1): uhb = 0.25 * np.roll(uhb, 1) + 0.5 * uhb + 0.25 * np.roll(uhb, -1)
            uhv = np.maximum(np.interp((th + np.pi) / (2 * np.pi) * NHb - 0.5, np.arange(-1, NHb + 1), np.r_[uhb[-1], uhb, uhb[0]]), 0.3)
            r_ = np.clip(u_ / uhv, 0, 1.03); s_ = np.clip((r_ - 0.5) / 0.5, 0, 1); s_ = s_ * s_ * (3 - 2 * s_)
            u_ = u_ * (1 + (1 / uhv - 1) * s_)
            uh1 = np.full(NHb, np.nan)
            for kk in np.unique(bh_): uh1[kk] = u_[hi_[bh_ == kk]].max()
            Lm_ = float(np.median(zb_[tl_m])) - z_new; p_ = lambda x: round(float(np.nanpercentile(x, 95) - np.nanpercentile(x, 5)) * 100 * Lm_, 1)
            hl_rep = {'hem_spread_cm_from': p_(uh0), 'hem_spread_cm_to': p_(uh1)}   # 5-95 % of the hem's lowest edge round the skirt
          zt_ = z_new - 0.015 * (1 - np.cos(th)) / 2
          P[tl_m, 2] = zb_[tl_m] - u_[tl_m] * (zb_[tl_m] - zt_[tl_m])
          tl_s[tl_m] = np.clip((zb_[tl_m] - P[tl_m, 2]) / L_new, 0, 1.2)
          # the outline round hips and thighs: body plus legwear (cloth not in the tunic), per 1 cm, 72 directions
          BWm = body.matrix_world; BPw = np.array([(BWm @ v.co)[:] for v in body.data.vertices]); oth = np.vstack([BPw, P[~tun_]])
          ax2 = np.array((0.0, pel[1])); NA = 72; ang = np.linspace(-np.pi, np.pi, NA, endpoint=False)
          dirs = np.stack([np.cos(ang), np.sin(ang)], 1); zbins = np.arange(z_new - 0.03, float(zb_[tl_m].max()) + 0.01, 0.01); Rq = np.zeros((len(zbins), NA))
          for bi, zz in enumerate(zbins):
            q = oth[np.abs(oth[:, 2] - zz) < 0.008][:, :2] - ax2
            if len(q) < 3: continue
            Rq[bi] = (q @ dirs.T).max(0)   # support function: the convex outline's reach in each direction
          # a direction's need is the support function (what is ahead of the cloth in that direction), smoothed round
          for _ in range(2): Rq = 0.25 * np.roll(Rq, 1, 1) + 0.5 * Rq + 0.25 * np.roll(Rq, -1, 1)
          clr = float(E('CLOTH_TUNIC_LONG_CLEAR_MM', '24')) / 1000
          q2 = P[tl_m, :2] - ax2; rr = np.linalg.norm(q2, axis=1) + 1e-9; aa = np.arctan2(q2[:, 1], q2[:, 0])
          ai = ((aa + np.pi) / (2 * np.pi) * NA) % NA; a0 = ai.astype(int) % NA; fa = ai - np.floor(ai)
          bi = np.clip(((P[tl_m, 2] - zbins[0]) / 0.01).round().astype(int), 0, len(zbins) - 1)
          need = (1 - fa) * Rq[bi, a0] + fa * Rq[bi, (a0 + 1) % NA] + clr
          # the cloth is never pulled in, and below each point it only goes out (a skirt does not tuck under)
          r_new = np.maximum(rr, need); out_ = np.zeros(n); out_[tl_m] = r_new - rr
          for _ in range(6): out_ = np.where(tl_m, np.maximum(out_, lap(out_, ed, n, 1, 0.5)), 0)
          rr2 = rr + out_[tl_m]; P[tl_m, :2] = ax2 + q2 / rr[:, None] * rr2[:, None]
          if HLEVEL:
            # the last few cm of the skirt smoothed: single hem faces stood out as spikes and flaps. Plan position
            # smoothed over the bottom band (fading out 30 % up), never inside the legs' clearance; the hem line's
            # own height smoothed along the hem only, so it is not pulled up
            wb_ = np.zeros(n); wb_[tl_m] = np.clip((tl_s[tl_m] - 0.7) / 0.3, 0, 1) ** 2
            Q_ = P[:, :2].copy()
            for _ in range(int(E('CLOTH_TUNIC_HEM_SMOOTH', '6'))): Q_ = Q_ + wb_[:, None] * (lap(Q_, ed, n, 1, 0.5) - Q_)
            q3 = Q_[tl_m] - ax2; r3a = np.linalg.norm(q3, axis=1) + 1e-9; r3 = np.maximum(r3a, need)
            P[tl_m, :2] = ax2 + q3 / r3a[:, None] * r3[:, None]; rr2 = r3
            hs_ = np.zeros(n, bool); hs_[hi_] = True; ring_ = ed[hs_[ed[:, 0]] & hs_[ed[:, 1]]]
            # the scan's hem is a staircase of faces: after the columns are levelled its risers still stand up to 3 cm
            # above the line, and the cloth folded at them like flaps. Every hem point goes onto the line; the cloth
            # within 4 cm of the hem (by distance over the cloth) follows by a smooth share of its nearest hem's move
            hi_t = hi_[tl_m[hi_]]
            zl_ = z_new - 0.015 * (1 - np.cos(th)) / 2; o0 = np.zeros(n); o0[hi_t] = zl_[hi_t] - P[hi_t, 2]
            Le_ = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1); ed_t = ed[tl_m[ed[:, 0]] & tl_m[ed[:, 1]]]; Le_t = np.linalg.norm(P[ed_t[:, 0]] - P[ed_t[:, 1]], axis=1)
            dh_ = dijkstra(n, ed_t, Le_t, {int(i): 0.0 for i in hi_t}); fo_ = np.clip(1 - dh_ / 0.04, 0, 1) ** 1.5 * tl_m
            o_ = o0.copy()
            for _ in range(40): o_ = lap(o_, ed_t, n, 1, 0.8); o_[hi_t] = o0[hi_t]
            P[:, 2] += o_ * fo_
            hl_rep['hem_rise_cm_p95_from'] = round(float(np.percentile(np.abs(o0[hi_t]), 95)) * 100, 1)
            hl_rep['hem_rise_cm_p95_to'] = round(float(np.percentile(np.abs(zl_[hi_t] - P[hi_t, 2]), 95)) * 100, 1)
          along[tl_m] = zt - P[tl_m, 2]; rad[tl_m] = rr2
          rep['tunic_long'] = {'hem_z_from': round(zh_old, 3), 'hem_z_to': round(z_new, 3), 'skirt_cm_from': round(L_old * 100, 1), 'skirt_cm_to': round(L_new * 100, 1),
                               'stretch': round(k_, 2), 'set_out_mm_p95': round(float(np.percentile(out_[tl_m], 95)) * 1000, 1), 'verts': int(tl_m.sum())}
          if HLEVEL: rep['tunic_long']['hem_level'] = hl_rep
  # ---- boundary loops: free hems (bottom of the torso piece, sleeve and leg ends) vs held edges (neckline, waistband)
  # Each boundary vertex is judged on its own, because scan garments often have one long boundary that runs
  # through neckline, armholes and hems: where the cloth lies on the root side of the edge (above a torso hem,
  # shoulder-side of a sleeve end) the edge hangs free; where the cloth lies away from the root it is held.
  bnd = [e for e in bm.edges if e.is_boundary]
  bv = np.array(sorted({v.index for e in bnd for v in e.verts}), int)
  nb_s = np.zeros((n, 3)); nb_c = np.zeros(n)
  np.add.at(nb_s, ed[:, 0], P[ed[:, 1]]); np.add.at(nb_s, ed[:, 1], P[ed[:, 0]]); np.add.at(nb_c, ed[:, 0], 1); np.add.at(nb_c, ed[:, 1], 1)
  free = np.zeros(n, bool); held = np.zeros(n, bool); nfree = 0
  if len(bv):
    # inward direction from each boundary edge into its one face, perpendicular to the edge, averaged on the vertices
    bpos = {int(v): i for i, v in enumerate(bv)}; w = np.zeros((len(bv), 3))
    for e in bnd:
      i0, i1 = e.verts[0].index, e.verts[1].index; t_ = P[i1] - P[i0]; t_ /= np.linalg.norm(t_) + 1e-12
      fc = np.mean([P[v.index] for v in e.link_faces[0].verts], 0); d_ = fc - (P[i0] + P[i1]) / 2; d_ -= (d_ @ t_) * t_
      d_ /= np.linalg.norm(d_) + 1e-12; w[bpos[i0]] += d_; w[bpos[i1]] += d_
    w /= np.maximum(np.linalg.norm(w, axis=1), 1e-9)[:, None]
    # Open slits: scan garments lose the strip of faces along UV seams (centre front and back, shoulder and yoke
    # lines), leaving two boundaries about a centimetre apart that face each other. They are not hems: close them
    # (both sides meet in the middle) and join them for smoothing, or fit and folds tear them open.
    P0 = P.copy(); ed0 = ed.copy()
    Bp = P[bv]; D = np.linalg.norm(Bp[:, None] - Bp[None], axis=2); facing = (w @ w.T) < -0.3
    ahead = np.einsum('ijk,ik->ij', Bp[None] - Bp[:, None], w) > 0.002
    cand = (D < 0.016) & facing & ahead; slit = cand.any(1)
    if slit.any():
      Dm = np.where(cand, D, np.inf); j1 = Dm.argmin(1)
      if FIT or FOLDS:
        t_ = np.einsum('ij,ij->i', Bp[j1] - Bp, w); shift = np.where(slit, 0.5 * t_, 0)[:, None] * w
        P[bv] = Bp + shift
      Dm[np.arange(len(bv)), j1] = np.inf; j2 = Dm.argmin(1); ok2 = np.isfinite(Dm[np.arange(len(bv)), j2])
      ve = np.r_[np.c_[bv[slit], bv[j1[slit]]], np.c_[bv[slit & ok2], bv[j2[slit & ok2]]]]
      ed = np.unique(np.sort(np.r_[ed, ve], 1), axis=0)
    rep['slit_verts'] = int(slit.sum())
    hang = np.where((region[bv] == 0)[:, None], UP[None, :], -AX[bv])
    # Judge each edge by where the bulk of the cloth within 6 cm lies along the hang axis (z on the torso, the limb
    # axis on sleeves and legs): an edge below that bulk hangs free, one above it is held. Local tangents mislead,
    # because scan_wear turns a short lip back at its edges and the hems are wavy.
    sc = np.zeros(len(bv))
    for i0 in range(0, len(bv), 64):
      ii = np.arange(i0, min(i0 + 64, len(bv))); Bi = P0[bv[ii]]
      d2 = ((P0[None] - Bi[:, None]) ** 2).sum(2); nbm = (d2 < 0.06 ** 2) & (comp[None] == comp[bv[ii]][:, None])
      hv = np.einsum('ijk,ik->ij', P0[None] - Bi[:, None], hang[ii])   # height of each cloth vertex above the edge
      mh = (hv * nbm).sum(1) / np.maximum(nbm.sum(1), 1); sc[ii] = np.clip(mh / 0.012, -1, 1)
    # smooth the score along the boundary so a stray vertex does not flip a hem
    bn = [[] for _ in bv]
    for e in bnd:
      i0, i1 = bpos[e.verts[0].index], bpos[e.verts[1].index]; bn[i0].append(i1); bn[i1].append(i0)
    for _ in range(4): sc = np.array([(sc[i] * 2 + sum(sc[j] for j in bn[i])) / (2 + len(bn[i])) for i in range(len(bv))])
    sc[slit] = 0
    # a free hem is also at the far end of its piece: the lower half of the torso cloth, the outer 40 % of a sleeve
    # or leg. Small holes and slit tips higher up (armpit gaps, the top of a back slit) hang free locally but must
    # not flare or collect hem dirt.
    far = np.zeros(len(bv), bool)
    for r_ in (0, 1, 2):
      m = region == r_
      if not m.any(): continue
      mb = region[bv] == r_
      if r_ == 0: far[mb] = P0[bv[mb], 2] < np.percentile(P0[m, 2], 50)
      else: far[mb] = along[bv[mb]] > np.percentile(along[m], 60)
    sc = np.where((sc > 0.25) & ~far, 0, sc)
    free[bv[sc > 0.25]] = True; held[bv[sc < -0.25]] = True; nfree = int((sc > 0.25).sum())
    if E('CLOTH_DEBUG'):
      for r_ in (0, 1, 2):
        m = region[bv] == r_
        if m.any(): print('BND region', r_, 'verts', int(m.sum()), 'free', int((sc[m] > 0.25).sum()), 'held', int((sc[m] < -0.25).sum()), 'zfree', np.round(np.percentile(P[bv[m & (sc > 0.25)], 2], [5, 50, 95]), 3) if (m & (sc > 0.25)).any() else '-', 'zheld', np.round(np.percentile(P[bv[m & (sc < -0.25)], 2], [5, 50, 95]), 3) if (m & (sc < -0.25)).any() else '-')
  Lw = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1)
  d_free = dijkstra(n, ed, Lw, {int(v): 0.0 for v in np.where(free)[0]}) if free.any() else np.full(n, np.inf)
  d_held = dijkstra(n, ed, Lw, {int(v): 0.0 for v in np.where(held)[0]}) if held.any() else np.full(n, np.inf)
  d_edge = np.minimum(d_free, d_held)
  d_hem = dijkstra(n, ed, Lw, {int(v): 0.0 for v in LY['hem'] if v < n}) if 'hem' in LY else np.full(n, np.inf)
  rep.setdefault('boundary_verts', []).append({'free': nfree, 'held': int(held.sum())})
  disp = np.zeros(n); fit_o = np.zeros(n); dvec = np.zeros((n, 3))
  # ---- FIT: ease over hollows (outward-only membrane), flare at free hems
  if FIT:
    cap = FIT_MM / 1000
    # gravity: cloth does not follow the body back in under a fullness above it (the bust, the shoulder blades, the
    # seat, the top of the thigh); it falls nearly straight from it and only slowly clings again. Per angle round
    # the hang axis, the hung radius is the widest point above less a cling slope; the cloth stands off by the gap.
    hgt = np.where(region == 0, P[:, 2], -along); kc = np.where(region == 0, 0.35, 0.15); hang = np.zeros(n)
    for r_ in (0, 1, 2):
      for sd in ((None,) if r_ == 0 else ('l', 'r')):
       for cc in np.unique(comp):
        m = ((region == r_) if sd is None else ((region == r_) & (side == sd))) & (comp == cc)
        if m.sum() < 30: continue
        idx = np.where(m)[0]; nb_ = 72; tb = np.floor((th[idx] + np.pi) / (2 * np.pi) * nb_).astype(int) % nb_
        for b_ in range(nb_):
          sel = idx[(tb == b_) | (tb == (b_ + 1) % nb_) | (tb == (b_ - 1) % nb_)]; own = idx[tb == b_]
          if len(own) == 0: continue
          o_ = np.argsort(-hgt[sel]); key = rad[sel][o_] - kc[sel][o_] * hgt[sel][o_]; rm = np.maximum.accumulate(key)
          pos = np.searchsorted(-hgt[sel][o_], -hgt[own], side='left')   # entries strictly above
          best = np.where(pos > 0, rm[np.maximum(pos - 1, 0)], -np.inf)
          hang[own] = np.clip(best + kc[own] * hgt[own] - rad[own], 0, None)
    # smooth over about 5 cm whatever the mesh density, or the angle bins print a ridge under each fullness
    it_h = int(np.clip((0.05 / max(np.median(np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1)), 1e-3)) ** 2, 3, 60))
    hang = np.clip(lap(np.minimum(hang, cap), ed, n, it_h, 0.5), 0, cap); 
    rep['hang_mm'] = {'mean': round(float(hang.mean()) * 1000, 2), 'p95': round(float(np.percentile(hang, 95)) * 1000, 2)}
    if E('CLOTH_NOHANG'): hang[:] = 0   # test switch: membrane and flare only
    o = hang.copy()   # the membrane then bridges between the hung parts (across the sternum, the small of the back)
    for _ in range(60):
      Q = P + N * o[:, None]; s = np.zeros_like(Q); c = np.zeros(n)
      np.add.at(s, ed[:, 0], Q[ed[:, 1]]); np.add.at(s, ed[:, 1], Q[ed[:, 0]]); np.add.at(c, ed[:, 0], 1); np.add.at(c, ed[:, 1], 1)
      tgt = ((s / np.maximum(c, 1)[:, None] - P) * N).sum(1); o = np.clip(np.maximum(o, tgt), 0, cap)
      o[held] = 0   # a neckline or waistband sits on the body
    hold_fall = np.clip(d_held / 0.05, 0, 1); o = o * hold_fall
    fl = (FLARE_MM / 1000) * np.clip(1 - d_free / 0.07, 0, 1) ** 2 * (0.6 + 0.8 * fbm(P / 0.08 + 3.1))
    o = lap(o + fl, ed, n, 3); disp += o; fit_o = o   # may be a little negative over bumps
    rep['fit_mm'] = {'mean': round(float(o.mean()) * 1000, 2), 'p95': round(float(np.percentile(o, 95)) * 1000, 2), 'max': round(float(o.max()) * 1000, 2)}
  # ---- stiffness (any shape pass): cloth cannot follow a bump smaller than a few centimetres (a nipple, a collar
  # bone edge, a knuckle of the spine). The scan shell copies them; the imported smooth normals hid them, but once
  # the shell is re-meshed they show. Let the shell sink up to 6.5 mm over such bumps (scan_wear removed the body
  # under it; where body faces remain, the poke-through gate below sets the cloth back on the skin).
  e_md = max(float(np.median(np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1))), 1e-3)
  if FIT or FOLDS or FOLDS_BIG or LAYER:
    Q = P + N * disp[:, None]; e_md = max(float(np.median(np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1))), 1e-3)
    it_s = int(np.clip((0.02 / e_md) ** 2, 2, 20))   # about 2 cm: never the broad curve of the chest
    d_in = ((lap(Q, ed, n, it_s, 0.6) - Q) * N).sum(1); sink = lap(np.clip(1.1 * d_in + 0.0006, -0.0065, 0), ed, n, 1, 0.5)   # flatten, never dimple
    sink *= np.clip(d_held / 0.03, 0, 1); disp += sink; rep['stiff_sink_mm_p5'] = round(float(np.percentile(sink, 5)) * 1000, 2)
  # ---- CHEST_SMOOTH: cloth over a flat chest bridges relief up to about 4 cm (what is left of the scan's nipples and
  # the edge of the pectoral after the 2 cm stiffness pass); front torso between the waist and the armpits only
  if CHEST and tor.any() and J('spine_01') is not None:
    Q = P + N * disp[:, None]; it_c = int(np.clip((CHEST_CM / 100 / e_md) ** 2, 4, 160))
    d_c = ((lap(Q, ed, n, it_c, 0.6) - Q) * N).sum(1)
    zone = tor * (P[:, 1] < pel[1]) * np.clip((P[:, 2] - J('spine_01')[2]) / 0.05, 0, 1) * np.clip((sp3[2] + 0.10 - P[:, 2]) / 0.05, 0, 1)
    zone = lap(zone.astype(float), ed, n, 3, 0.5)
    sinkc = lap(np.clip(1.0 * d_c + 0.0004, -0.012, 0), ed, n, 2, 0.5) * zone * np.clip(d_held / 0.03, 0, 1)
    disp += sinkc; rep['chest_sink_mm_p2'] = round(float(np.percentile(sinkc[zone > 0.5], 2)) * 1000, 2) if (zone > 0.5).any() else 0
  # ---- FOLDS
  if FOLDS:
    A_ = FOLD_MM / 1000; arc = th * np.maximum(rad, 0.02)
    # gravity drape: near-vertical ridges along the hang, growing from the support to the hem; they wander a little
    warp = fbm(P / 0.15 + 7.7) - 0.5
    span = np.array([max(1e-3, np.percentile(along[region == r_], 98)) if (region == r_).any() else 1 for r_ in (0, 1, 2)])[region]
    s_g = np.clip(along / span, 0, 1) ** 0.9
    lam_g = np.where(region == 0, 0.065, 0.045)
    ph = 2 * np.pi * (arc / lam_g + 0.9 * warp + 0.15 * along / 0.1)
    loose = 0.45 + 1.1 * np.clip(fit_o / 0.008, 0, 1.4)   # cloth that stands off has room to fold; clinging cloth does not
    drape = np.maximum(s_g, 0.6 * np.clip(fit_o / 0.01, 0, 1)) * loose * (0.5 + 0.5 * np.cos(ph)) ** 2.6 * (0.55 + 0.9 * fbm(P / 0.06 + 1.3))
    if FOLDS_BIG: drape *= 0.5   # the big folds carry the drape; the small ripples only texture them
    # compression: zigzag rings at the elbows, knees and waist, strongest on the bending side
    comp = np.zeros(n)
    for (kind, sd), L1 in joint_t.items():
      m = (region == (1 if kind == 'arm' else 2)) & (side == sd)
      if not m.any(): continue
      u = along[m] - L1; gate = np.exp(-(u / 0.055) ** 2)
      bend = 0.45 + 0.55 * (0.5 + 0.5 * np.cos(th[m] - (np.pi / 2 if kind == 'arm' else np.pi)))   # inner elbow / back of knee
      comp[m] += gate * bend * (0.5 + 0.5 * np.sin(2 * np.pi * u / 0.02 + 1.4 * np.sin(2 * th[m] + 0.7))) ** 2
    if tor.any() and J('spine_01') is not None:
      u = P[tor, 2] - J('spine_01')[2]; gate = np.exp(-(u / 0.045) ** 2)
      comp[tor] += 0.8 * gate * (0.5 + 0.5 * np.sin(2 * np.pi * u / 0.024 + 1.2 * np.sin(3 * th[tor]))) ** 2
    # tension lines fanning from the shoulder points (toward the opposite hip) and the hips (toward the crotch)
    ten = np.zeros(n)
    for sd, sg in (('l', 1), ('r', -1)):
      for root, tgt in ((J('upperarm_' + sd) + np.array((0, 0, 0.03)), np.array((-sg * 0.10, 0, -0.30))), (J('thigh_' + sd) + np.array((sg * 0.04, 0, 0.02)), np.array((-sg * 0.08, 0, -0.10)))):
        v = P - root; v = v - (v * N).sum(1, keepdims=True) * N; r = np.linalg.norm(v, axis=1) + 1e-9
        tg = tgt - (N @ tgt)[:, None] * N; tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        ca = np.clip((v * tg).sum(1) / r, -1, 1); ang = np.arccos(ca)
        fan = np.clip(1 - ang / 0.6, 0, 1); ridge = np.maximum(0, np.cos(ang * 9 + 2 * fbm(P / 0.05))) ** 5
        ten += fan * ridge * np.exp(-r / 0.09) * (1 - np.exp(-r / 0.02))
    fold = A_ * (0.9 * drape + 0.75 * np.clip(comp, 0, 1.2) + 0.45 * np.clip(ten, 0, 1))
    fold = lap(fold, ed, n, 2, 0.4); fold *= np.clip(d_held / 0.025, 0, 1)   # a held edge lies flat
    disp += fold; rep['fold_mm'] = {'mean': round(float(fold.mean()) * 1000, 2), 'p95': round(float(np.percentile(fold, 95)) * 1000, 2), 'max': round(float(fold.max()) * 1000, 2)}
  else: fold = np.zeros(n)
  # ---- FOLDS_BIG: the folds a viewer sees from 20 m are few and broad: a handful of deep hanging folds below the
  # shoulders and the waist, and the deep bend-side folds at the elbows and knees. Rounded crests, broad valleys.
  if FOLDS_BIG:
    A2 = BIG_MM / 1000; arc2 = th * np.maximum(rad, 0.02)
    span2 = np.array([max(1e-3, np.percentile(along[region == r_], 98)) if (region == r_).any() else 1 for r_ in (0, 1, 2)])[region]
    s_b = np.clip(along / span2, 0, 1) ** 0.8
    lam_b = np.where(region == 0, 0.15, 0.08); warp2 = fbm(P / 0.30 + 5.1) - 0.5
    ph2 = 2 * np.pi * (arc2 / lam_b + 0.6 * warp2 + 0.12 * along / 0.2)
    loose2 = np.clip(fit_o / 0.006, 0, 1) if FIT else np.full(n, 0.5)
    wb = (0.3 + 0.7 * s_b) * (0.45 + 0.55 * loose2) * np.clip(d_held / 0.05, 0, 1) * (0.7 + 0.6 * fbm(P / 0.12 + 6.6))
    big = A2 * wb * ((0.5 + 0.5 * np.cos(ph2)) ** 2.2 - 0.25)
    big = np.maximum(big, -(0.7 * np.clip(fit_o, 0, None) + 0.0015))   # a valley goes in to the body, never through it
    for (kind, sd), L1 in joint_t.items():
      m = (region == (1 if kind == 'arm' else 2)) & (side == sd)
      if not m.any(): continue
      u = along[m] - L1; gate = np.exp(-(u / 0.08) ** 2)
      bend = np.clip(np.cos(th[m] - (np.pi / 2 if kind == 'arm' else np.pi)), 0, 1) ** 1.5
      big[m] += 0.6 * A2 * gate * bend * (0.5 + 0.5 * np.sin(2 * np.pi * u / 0.04 + 1.1 * np.sin(2 * th[m]))) ** 1.5
    big = lap(big, ed, n, 2, 0.5); disp += big
    rep['folds_big_mm'] = {'p5': round(float(np.percentile(big, 5)) * 1000, 2), 'p95': round(float(np.percentile(big, 95)) * 1000, 2), 'max': round(float(big.max()) * 1000, 2)}
  # ---- TORSO_FOLDS: at field distance (a figure 60-120 px tall) the legs' folds read and the torso's do not: the
  # torso is wider, its folds were tuned for the limbs (15 cm round, eased in under the held chest), and nothing in the
  # albedo marks them. Here: long folds round the torso (CLOTH_TORSO_FOLDS_CM (13) apart, at least 6), hanging from the chest
  # and deepening to the hem (CLOTH_TORSO_FOLDS_MM (32) peak to valley before clamps), with broad crests and narrow valleys as hanging cloth has;
  # the valleys are then shaded into the albedo (fold_shade, below), which is what carries them at a distance.
  fold_sh = np.zeros(n); fold_bd = np.zeros(n)
  if TFOLDS:
    At = float(E('CLOTH_TORSO_FOLDS_MM', '32')) / 1000; lam_t = float(E('CLOTH_TORSO_FOLDS_CM', '13')) / 100
    # hang from the upper chest (spine_03 + 16 cm, under the collarbone, where a tunic's folds start under the yoke) down to its lowest edge
    mt = (region == 0) | (lay == 1); z_top = sp3[2] + 0.16
    if TFIELD and J('upperarm_l') is not None:   # field: hang from the shoulder line, so they show from the chest down
      z_top = max(z_top, float(J('upperarm_l')[2]) - 0.03)
    z_bot = float(np.percentile(P[mt, 2], 2)) if mt.any() else pel[2] - 0.3
    st = np.clip((z_top - P[:, 2]) / max(z_top - z_bot, 0.1), 0, 1) ** (0.4 if TFIELD else 0.6) * mt
    loose_t = np.clip(fit_o / 0.006, 0, 1) if FIT else np.full(n, 0.5)
    # a whole number of folds round the torso, phased by angle (not arc length, which slants the lines wherever the
    # radius changes with height and breaks them at the centre back)
    nf_ = int(max(6, round(2 * np.pi * float(np.median(rad[mt])) / lam_t))) if mt.any() else 5
    warp_t = fbm(P / 0.60 + 8.2) - 0.5   # gentle: long, coherent lines
    ph_t = nf_ * th + 2 * np.pi * 0.25 * warp_t
    prof = (0.5 + 0.5 * np.cos(ph_t)) ** 0.35 - 0.72   # broad crest, narrow valley, mean about 0
    wt = st * np.clip(d_held / 0.06, 0, 1) * (0.55 + 0.45 * loose_t) * (0.85 + 0.3 * fbm(P / 0.50 + 9.9))
    tf = At * wt * prof; tf = np.maximum(tf, -(0.7 * np.clip(fit_o, 0, None) + 0.0015)) if FIT else np.maximum(tf, -0.002)
    tf = lap(tf, ed, n, 2, 0.5); disp += tf
    # the shading follows the fold lines unclamped (a tight tunic's valley cannot go in, but it still creases)
    fold_sh = lap(wt * prof, ed, n, 2, 0.5)
    rep['torso_folds_n'] = nf_; rep['torso_folds_mm'] = {'p5': round(float(np.percentile(tf[mt], 5)) * 1000, 2) if mt.any() else 0, 'p95': round(float(np.percentile(tf[mt], 95)) * 1000, 2) if mt.any() else 0, 'max': round(float(tf.max()) * 1000, 2)}
    # (the big folds' own phase is warped into patches, so only these lines are shaded)
    # torso only (the limbs already read), each side scaled to its own spread so the deepest tenth is a full valley
    ms_ = mt; fold_sh *= ms_
    if mt.any():
      lo_, hi_ = -float(np.percentile(fold_sh[ms_], 8)), float(np.percentile(fold_sh[ms_], 92))
      fold_sh = np.clip(np.where(fold_sh < 0, fold_sh / max(lo_, 1e-4), fold_sh / max(hi_, 1e-4)), -1, 1)
    if TFIELD and mt.any():
      # TORSO_FIELD: the same folds as broad tone (+1 down the middle of each valley, -1 along each crest, a full
      # half-period wide), for the field shot and for the texture's smaller mips, where the crease line is gone
      fold_bd = lap(wt * -np.cos(ph_t), ed, n, 2, 0.5) * mt
      fold_bd = np.clip(fold_bd / max(float(np.percentile(np.abs(fold_bd[mt]), 90)), 1e-4), -1, 1)
  # ---- BLOUSE: a belted tunic's cloth is drawn up and bags out over the belt, and that overhang, with its shadow on
  # the belt, is what tells a belted tunic at field size. Above the belt's top edge the cloth goes out by up to
  # CLOTH_BLOUSE_MM (18) at about 2.5 cm, easing back by 12 cm (front and back full, the sides under the arms at 45 %),
  # with small puckers round it (about 7 cm apart) where it bunches into the belt; the lowest 2.5 cm is drawn down
  # (up to 6 mm) so the bag hangs over the belt's edge; the band itself stands 1.5 mm out (the strap) and the cloth
  # just past both edges is pressed in 1 mm. Needs a belt in the albedo (find_belt).
  if BLOUSE and hasB:
    tor_ = (region == 0) & (lay != 0) if 'lay' in LY else (region == 0)
    Ab = float(E('CLOTH_BLOUSE_MM', '22')) / 1000; h = -bt_v
    prof_b = np.where(h > 0, np.clip(h / 0.018, 0, 1) ** 0.6 * np.exp(-np.clip(h - 0.018, 0, None) / 0.03), 0)
    nfb = int(max(8, round(2 * np.pi * float(np.median(rad[tor_ & (np.abs(h) < 0.05)])) / 0.07))) if (tor_ & (np.abs(h) < 0.05)).any() else 12
    pk = 0.8 + 0.2 * np.cos(nfb * th + 2 * np.pi * 0.3 * (fbm(P / 0.3 + 3.3) - 0.5))
    sidew = 0.75 + 0.25 * np.abs(np.cos(th))
    out_b = Ab * prof_b * pk * sidew * tor_
    strap = 0.0015 * np.clip(np.minimum(bt_v, bb_v) / 0.003, 0, 1) * tor_
    press = -0.001 * (np.exp(-(np.maximum(-bt_v, 0) / 0.004) ** 2) * (bt_v < 0) + np.exp(-(np.maximum(-bb_v, 0) / 0.004) ** 2) * (bb_v < 0)) * tor_
    bl = lap(out_b + strap + press, ed, n, 1, 0.5); disp += bl
    drop = 0.006 * np.clip(1 - h / 0.018, 0, 1) * (h > 0) * sidew * tor_
    dvec[:, 2] -= lap(drop, ed, n, 1, 0.5)
    rep['blouse'] = {'out_mm_max': round(float(bl.max()) * 1000, 1), 'puckers': nfb, 'verts': int((out_b > 0.002).sum())}
  elif BLOUSE: rep['blouse'] = {'skipped': 'no belt in the albedo'}
  # ---- SKIRT_FLARE: below the belt (or over a hem's last CLOTH_SKIRT_FLARE_START_CM, 10, without one) the tunic's skirt
  # stands out from the hips as cut cloth does, up to CLOTH_SKIRT_FLARE_MM (30, at most a quarter of the skirt's
  # length) at the hem, growing as the 1.6 power of the way down, in about 8 soft tubes round (godets): the outline
  # widens and the hem waves, which is what reads at field size. Only the tunic's own cloth (CLOTH_LAYER's top layer,
  # or a torso piece with a free hem below the start), never trousers.
  if SFLARE:
    tun = ((lay == 1) & (region != 1)) if 'lay' in LY else (region == 0)
    hemv = tun & free
    if hemv.sum() < 10: rep['skirt_flare'] = {'skipped': 'no free tunic hem'}
    else:
      NBf = 16; secf = ((th + np.pi) / (2 * np.pi) * NBf).astype(int) % NBf; zh = np.full(NBf, np.nan)
      for k in range(NBf):
        if (hemv & (secf == k)).any(): zh[k] = float(np.median(P[hemv & (secf == k), 2]))
      okf = ~np.isnan(zh); zh = np.interp(np.arange(NBf), np.flatnonzero(okf), zh[okf], period=NBf)
      zhv = np.interp((th + np.pi) / (2 * np.pi) * NBf - 0.5, np.arange(-1, NBf + 1), np.r_[zh[-1], zh, zh[0]])
      zsv = (BT['cur'](BT['bot'], th) if hasB else zhv + float(E('CLOTH_SKIRT_FLARE_START_CM', '10')) / 100)
      L_ = np.maximum(zsv - zhv, 0.03); sf = np.where(P[:, 2] >= zhv - 0.01, np.clip((zsv - P[:, 2]) / L_, 0, 1.05), 0) * tun
      if HLEVEL and tl_m.any():   # the recut skirt's hem dips below the sector median in places: those points kept no
        sf = np.clip((zsv - P[:, 2]) / L_, 0, 1.05) * tun   # flare beside full-flare ones and stood out as flaps
      Fm = np.minimum(float(E('CLOTH_TUNIC_LONG_FLARE_MM', '60') if tl_m.any() else E('CLOTH_SKIRT_FLARE_MM', '30')) / 1000, 0.25 * float(np.median(L_)))
      ng = 8; god = 0.7 + 0.3 * np.cos(ng * th + 2 * np.pi * 0.35 * (fbm(P / 0.4 + 6.1) - 0.5))
      fl = Fm * sf ** 1.6 * god * (0.6 + 0.4 * np.abs(np.cos(th)))
      fl = lap(fl, ed, n, 6 if (HLEVEL and tl_m.any()) else 2, 0.5); disp += fl
      rep['skirt_flare'] = {'flare_mm_max': round(float(fl.max()) * 1000, 1), 'skirt_cm': round(float(np.median(L_)) * 100, 1), 'from': 'belt' if hasB else 'hem', 'verts': int((fl > 0.002).sum())}
  # ---- MOTION: in the bend zones the skin folds in on itself, so cloth that stands off there runs into the other side
  # (the arm, the other thigh, the forearm): ease the stand-off out there. The weights are smoothed below.
  bendz = np.zeros(n)
  if MOTION:
    for sd, sg in (('l', 1), ('r', -1)):
      if J('upperarm_' + sd) is not None: bendz += np.exp(-np.sum((P - (J('upperarm_' + sd) + np.array((-sg * 0.03, 0, -0.07)))) ** 2, 1) / 0.06 ** 2)
      for kind, jn_ in (('arm', 'lowerarm_'), ('leg', 'calf_')):
        if J(jn_ + sd) is None: continue
        m = (region == (1 if kind == 'arm' else 2)) & (side == sd)
        bs_ = np.clip(np.cos(th - (np.pi / 2 if kind == 'arm' else np.pi)), 0, 1)
        bendz += m * bs_ * np.exp(-np.sum((P - J(jn_ + sd)) ** 2, 1) / 0.06 ** 2)
    bendz += np.exp(-np.sum((P - np.array((0, pel[1], pel[2] - 0.10))) ** 2, 1) / 0.07 ** 2)
    # arms down from the T rest (every walk, every idle): the underside of the upper arm and the side of the torso it
    # comes to rest on press together, so the cloth on both must lie on the skin there
    for sd, sg in (('l', 1), ('r', -1)):
      if J('upperarm_' + sd) is None or ('arm', sd) not in joint_t: continue
      m = (region == 1) & (side == sd); L1 = joint_t[('arm', sd)]
      bendz += m * np.clip(np.cos(th), 0, 1) * np.clip(1 - along / (0.8 * L1), 0, 1)
      ua = J('upperarm_' + sd)
      bendz += tor * np.clip(sg * N[:, 0], 0, 1) * np.clip((P[:, 2] - (ua[2] - 0.30)) / 0.05, 0, 1) * np.clip((ua[2] + 0.02 - P[:, 2]) / 0.04, 0, 1) * np.clip((sg * P[:, 0] - 0.08) / 0.04, 0, 1)
    bendz = lap(np.clip(bendz, 0, 1), ed, n, 2, 0.5); disp = np.where(disp > 0, disp * (1 - 0.9 * bendz), disp)
    # and in the heart of those zones lie closer than scan_wear's 4 mm (the skin under it is cut away, so nothing shows
    # at rest; in motion the other side then meets cloth that is on its skin, not 4 mm off it)
    disp -= 0.0028 * np.clip((bendz - 0.3) / 0.5, 0, 1)
    rep['motion_bend_verts'] = int((bendz > 0.5).sum())
  if SHAPE:
    # gate: garment points inside the body, where the body still has faces near them (scan_wear removed those under
    # the garment). Easing out over a hollow can run the cloth into the arm at the armpit or the other thigh, so
    # wherever it does, the offset is halved (and smoothed) until it clears; any point still inside, including
    # those the scan shell already had, is set on the skin 1.5 mm out. The flags must not add any.
    def inside_mask(Q, every=1):
      m = np.zeros(len(Q), bool)
      for i in range(0, len(Q), every):
        loc, nn, _, dd = body_bvh.find_nearest(Vector(Q[i]))
        if loc is not None and dd < 0.01 and (Vector(Q[i]) - loc).dot(nn) < -0.0005: m[i] = True
      return m
    every = max(1, n // 6000); before = int(inside_mask(P, every).sum())
    for _ in range(6):
      bad = inside_mask(P + N * disp[:, None] + dvec)
      if not bad.any(): break
      grow = lap(bad.astype(float), ed, n, 2, 0.6) > 0.05; disp[grow] *= 0.4
    P2 = P + N * disp[:, None] + dvec; bad = inside_mask(P2)
    for i in np.where(bad)[0]:
      loc, nn, _, dd = body_bvh.find_nearest(Vector(P2[i])); P2[i] = np.array(loc + nn * 0.0015)
    rep['inside_body_sampled'] = {'before': before, 'after': int(inside_mask(P2, every).sum()), 'set_on_skin': int(bad.sum())}
    for v in bm.verts: v.co = Mi @ Vector(P2[v.index])
    bm.to_mesh(me); me.update(); disp = ((P2 - P) * N).sum(1); P = P2
  bm.free()
  # MOTION: loose cloth and cloth over a bend should not copy every small bone of the skin under it, or it creases
  # and pinches where the skin does; smooth its weights over about 4 cm (4 influences kept, renormalised)
  if MOTION and W_ and E("CLOTH_MOTION_WEIGHTS", "1") == "1":
    gn = list(W_.keys()); Wm = np.stack([W_[k] for k in gn], 1)
    loose_m = np.clip(fit_o / 0.006, 0, 1) if FIT else np.zeros(n)
    # only loose cloth below the waist (a tunic's skirt, loose trouser legs): smoothing weights where the arm meets the
    # torso hands the torso cloth some of the arm's motion and drives it into the body (walk check: 0.46 -> 0.85 %)
    low = np.clip((J('spine_01')[2] - P[:, 2]) / 0.05, 0, 1) if J('spine_01') is not None else np.ones(n)
    mix = np.clip(0.8 * loose_m * low * (1 - bendz), 0, 1)
    it_w = int(np.clip((0.04 / e_md) ** 2, 4, 40)); Ws = lap(Wm, ed, n, it_w, 0.5)
    Wn = Wm * (1 - mix[:, None]) + Ws * mix[:, None]
    o4 = np.argsort(-Wn, 1)[:, :4]; keep = np.zeros_like(Wn, bool); np.put_along_axis(keep, o4, True, 1)
    Wn = np.where(keep & (Wn > 1e-3), Wn, 0); Wn /= np.maximum(Wn.sum(1, keepdims=True), 1e-9)
    ch = np.where(np.abs(Wn - Wm).sum(1) > 2e-3)[0]
    for j, k in enumerate(gn):
      vg = g.vertex_groups[k]; vg.remove(ch.tolist())
      for i in ch[Wn[ch, j] > 0]: vg.add([int(i)], float(Wn[i, j]), 'REPLACE')
    rep['motion_reweighted_verts'] = int(len(ch))
  # ARMPIT: in the walk the arm swings into the torso and the closed body's own upper arm goes 2.5-4 cm into its side
  # (no cloth can stay clean there, and the W body has no skin under the sleeve), so the sleeve's underside at the
  # armpit takes up to CLOTH_ARMPIT_MIX (0.35) of the weights of the torso cloth beside it: the underarm cloth stays with
  # the side seam, as a cut-in sleeve does, and the arm moves inside it instead of carrying the cloth into the body.
  # Band: the upper arm's first CLOTH_ARMPIT_CM (10) and its underside (half-way round), eased in over 3 cm.
  if ARMPIT and W_:
    from mathutils.kdtree import KDTree
    gn = list(W_.keys()); Wm = np.stack([W_[k] for k in gn], 1); APC = float(E('CLOTH_ARMPIT_CM', '10')) / 100
    mixa = np.zeros(n); tgt = np.zeros_like(Wm)
    for sd in 'lr':
      ua = J('upperarm_' + sd)
      if ua is None: continue
      ma = (region == 1) & (side == sd); mt_ = (region == 0) & (side == sd) & (np.abs(P[:, 2] - ua[2]) < 0.25)
      if ma.sum() < 10 or mt_.sum() < 10: continue
      under = np.clip(np.cos(th) * 1.4, 0, 1)   # th = 0 toward the ground on the arm frame
      band = np.clip((APC - along) / 0.03, 0, 1) * under
      kd = KDTree(int(mt_.sum())); ti = np.flatnonzero(mt_)
      for j, i in enumerate(ti): kd.insert(P[i], j)
      kd.balance()
      for i in np.flatnonzero(ma & (band > 0)):
        nb_ = kd.find_n(P[i], 6); wsum_ = 0; acc = np.zeros(len(gn))
        for co, j, d in nb_: w_ = 1 / (d + 0.005); acc += w_ * Wm[ti[j]]; wsum_ += w_
        tgt[i] = acc / wsum_; mixa[i] = band[i]
    mixa = lap(mixa, ed, n, 3, 0.5) * float(E('CLOTH_ARMPIT_MIX', '0.35')); hasT = tgt.sum(1) > 0.5
    mixa = np.where(hasT, mixa, 0)
    Wn = Wm * (1 - mixa[:, None]) + tgt * mixa[:, None]
    o4 = np.argsort(-Wn, 1)[:, :4]; keep = np.zeros_like(Wn, bool); np.put_along_axis(keep, o4, True, 1)
    Wn = np.where(keep & (Wn > 1e-3), Wn, 0); Wn /= np.maximum(Wn.sum(1, keepdims=True), 1e-9)
    ch = np.where(np.abs(Wn - Wm).sum(1) > 2e-3)[0]
    for j, k in enumerate(gn):
      vg = g.vertex_groups[k]; vg.remove(ch.tolist())
      for i in ch[Wn[ch, j] > 0]: vg.add([int(i)], float(Wn[i, j]), 'REPLACE')
    rep['armpit_reweighted_verts'] = int(len(ch)); rep['armpit_mix_max'] = round(float(mixa.max()), 2)
  # TUNIC_LONG weights: a skirt to mid-thigh that only follows the pelvis is run through by the thigh at every forward
  # step. Each skirt point takes the weights of the nearest leg skin at its height, more with depth: up to
  # CLOTH_TUNIC_LONG_LEG (0.6) at the hem, as the power 1.3 of the way down, kept to 4 influences.
  if tl_m.any():
    from mathutils.kdtree import KDTree
    # the leg to follow: the body's own thigh skin, and the legwear's cloth over it (a W body has no skin under long
    # trousers, so there the trousers stand in for the thigh)
    bnames = [vg.name for vg in body.vertex_groups]; BWm = body.matrix_world; lb_ = tuple(E('CLOTH_TUNIC_LONG_BONES', 'thigh').split(','))
    lv = [(BWm @ v.co, {bnames[gg.group]: gg.weight for gg in v.groups}) for v in body.data.vertices
          if any(bnames[gg.group].startswith(lb_) and gg.weight > 0.3 for gg in v.groups)]
    lv += [(Vector(P[v.index]), {names[gg.group]: gg.weight for gg in v.groups}) for v in me.vertices
           if v.index < n and lay[v.index] != 1 and any(names[gg.group].startswith(lb_) and gg.weight > 0.3 for gg in v.groups)]
    kd = KDTree(max(1, len(lv)))
    for j, (co_, _) in enumerate(lv): kd.insert(co_, j)
    kd.balance()
    Wc = {}
    for v in me.vertices:
      if tl_m[v.index]: Wc[v.index] = {names[gg.group]: gg.weight for gg in v.groups}
    lmax = float(E('CLOTH_TUNIC_LONG_LEG', '0.45')); nch = 0
    for i, w0 in Wc.items():
      mx = lmax * min(1.0, tl_s[i]) ** 1.3
      if mx < 0.01: continue
      co, j, d = kd.find(Vector(P[i]))
      if j is None: continue
      wl = lv[j][1]
      ks = set(w0) | set(wl); w1 = {k: (1 - mx) * w0.get(k, 0) + mx * wl.get(k, 0) for k in ks}
      top = sorted(w1.items(), key=lambda t: -t[1])[:4]; sw = sum(w_ for _, w_ in top) or 1
      for k in w0:
        if k in g.vertex_groups: g.vertex_groups[k].remove([i])
      for k, w_ in top:
        if w_ <= 1e-3: continue
        vg = g.vertex_groups.get(k) or g.vertex_groups.new(name=k); vg.add([i], w_ / sw, 'REPLACE')
      nch += 1
    rep['tunic_long']['leg_weighted_verts'] = nch; rep['tunic_long']['leg_mix_max'] = round(lmax, 2)
  # 16 Dec (Ama, full cloth set): the fold and fit passes move the tunic after the split, its valleys sank behind the
  # underlap strip and the strip showed as a flat band under the top. Last shape step: every underlap vertex sits at
  # least CLOTH_UNDERLAP_MM (3) inside the tunic, measured along the outward direction from the body's axis.
  if 'lay' in LY and (np.asarray(LY['lay']) == 2).any():
    lay2 = np.asarray(LY['lay']); nl = min(len(lay2), len(me.vertices)); Pc = np.array([(Mw @ v.co)[:] for v in me.vertices])
    tf_ = [p for p in me.polygons if all(vi < nl and lay2[vi] == 1 for vi in p.vertices)]
    if tf_:
      vs_ = [Vector(Pc[i]) for i in range(len(Pc))]; tt_ = BVHTree.FromPolygons(vs_, [list(p.vertices) for p in tf_])
      UM = float(E('CLOTH_UNDERLAP_MM', '3')) / 1000; Mi_ = Mw.inverted(); moved_ = 0
      for i in np.nonzero(lay2[:nl] == 2)[0]:
        p_ = Vector(Pc[i]); r_ = Vector((p_.x - pel[0], p_.y - pel[1], 0))
        if r_.length < 1e-6: continue
        r_.normalize(); hit = tt_.ray_cast(p_ - r_ * 0.05, r_, 0.12)
        if hit[0] is None: continue
        s_ = (hit[0] - p_).dot(r_)   # how far the tunic is outside this vertex
        if s_ < UM: me.vertices[int(i)].co = Mi_ @ (p_ - r_ * (UM - s_)); moved_ += 1
      me.update(); rep['underlap_tucked'] = moved_
  # ---------------------------------------------------------------- texture work (BUILD, WEAR, LAYER)
  if BUILD or WEAR or LAYER or TFOLDS or BELT or BLOUSE or LEATH:
    mt = me.materials[0]; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
    an = bs.inputs['Base Color'].links[0].from_node if bs.inputs['Base Color'].is_linked else None
    aim = an.image if an is not None and an.type == 'TEX_IMAGE' else None
    if aim is None:
      c0 = np.array(bs.inputs['Base Color'].default_value[:3]); c0 = np.where(c0 <= 0.0031308, c0 * 12.92, 1.055 * c0 ** (1 / 2.4) - 0.055)
      aim = bpy.data.images.new('cloth_albedo', 2048, 2048); aim.pixels.foreach_set(np.tile(np.r_[c0, 1], 2048 * 2048).astype(np.float32))
      an = nt.nodes.new('ShaderNodeTexImage'); an.image = aim; nt.links.new(an.outputs['Color'], bs.inputs['Base Color'])
    S = aim.size[0]; Al = np.array(aim.pixels[:], np.float32).reshape(aim.size[1], aim.size[0], 4)
    # per-vertex fields to rasterise: position (3), normal (3), grain (3), along, arc, region, d_free, d_held, seam dists...
    grain = AX.copy(); arc = th * np.maximum(rad, 0.02)
    seams = {}
    if BUILD:
      # torso: plane through the spine and the body's side axis -> side seams and shoulder seams; centre front/back of
      # the legwear -> crotch seam; limbs: outseam + inseam (plane of the limb axis and the front), sleeve underarm seam
      g_side = P[:, 1] - pel[1]; seams['torso'] = iso_dist(np.where(tor, g_side, 1.0), ed, P, tor)
      for sd in 'lr':
        for kind, rt in (('arm', 'upperarm_'), ('leg', 'thigh_')):
          m = (region == (1 if kind == 'arm' else 2)) & (side == sd)
          if not m.any(): continue
          gg = np.cos(th) if kind == 'leg' else np.where(np.cos(th) > -0.3, np.sin(th), 1.0)   # leg (0 = front): outseam + inseam at the sides; arm (0 = down): the under seam
          seams.setdefault('limb', np.full(n, np.inf)); dl = iso_dist(np.where(m, gg + 1e-6, 1.0), ed, P, m); seams['limb'] = np.minimum(seams['limb'], dl)
      leg_i = region == 2
      if leg_i.any() or (tor & (P[:, 2] < pel[2] + 0.02)).any():
        mm = (leg_i | tor) & (P[:, 2] < pel[2] + 0.05) & (np.abs(P[:, 0]) < 0.12) & (legw > 0.05)
        seams['crotch'] = iso_dist(np.where(mm, P[:, 0] + 1e-6, 1.0), ed, P, mm)
      if (region == 1).any() and tor.any():   # armhole: where the sleeve meets the body
        seams['armhole'] = iso_dist(armw - 0.5, ed, P)
    seam_d = np.min(np.stack([v for v in seams.values()] + [np.full(n, np.inf)]), 0)
    # seam along-coordinate for stitch dashes: vertical seams -> height; round seams (armhole, hems) -> arc
    s_al = np.where(np.isfinite(seam_d) & (seams.get('armhole', np.full(n, np.inf)) <= seam_d), arc, np.where(region == 0, P[:, 2], along))
    # wear fields
    up_ = np.clip(N[:, 2], 0, 1) ** 1.5
    kneef = np.zeros(n); seat = np.zeros(n); elbow = np.zeros(n); pit = np.zeros(n); cback = np.zeros(n); innr = np.zeros(n); hipw = np.zeros(n)
    for sd, sg in (('l', 1), ('r', -1)):
      if J('calf_' + sd) is not None: kneef += np.exp(-np.sum((P - (J('calf_' + sd) + (0, -0.05, 0))) ** 2, 1) / 0.06 ** 2)
      if J('lowerarm_' + sd) is not None: elbow += np.exp(-np.sum((P - (J('lowerarm_' + sd) + (0, 0.03, 0))) ** 2, 1) / 0.05 ** 2)
      if J('upperarm_' + sd) is not None:
        ap = J('upperarm_' + sd) + np.array((-sg * 0.03, 0.0, -0.09)); pit += np.exp(-np.sum((P - ap) ** 2, 1) / 0.055 ** 2)
        hp = np.array((sg * 0.16, -0.03, pel[2] - 0.12)); hipw += np.exp(-np.sum((P - hp) ** 2, 1) / 0.07 ** 2)   # where the hands rest
      if J('thigh_' + sd) is not None: innr += (region == 2) * (side == sd) * np.clip(-sg * (P[:, 0] - J('thigh_' + sd)[0]) / 0.06, 0, 1)
    seat = np.exp(-((P[:, 2] - (pel[2] - 0.06)) / 0.08) ** 2) * np.clip((P[:, 1] - pel[1]) / 0.08, 0, 1) * np.clip(1 - np.abs(P[:, 0]) / 0.18, 0, 1)
    if nk is not None and J('spine_02') is not None:
      cback = np.exp(-(P[:, 0] / 0.07) ** 2) * np.clip((P[:, 1] - pel[1]) / 0.06, 0, 1) * np.exp(-((P[:, 2] - (J('spine_02')[2] + 0.12)) / 0.10) ** 2)
    sidez = tor * np.clip((np.abs(P[:, 0]) - 0.10) / 0.06, 0, 1) * np.exp(-((P[:, 2] - (sp3[2] - 0.12)) / 0.12) ** 2)   # arm rub
    lowleg = (region == 2) * np.clip(1 - d_free / 0.18, 0, 1)
    F = np.concatenate([P, N, grain, np.stack([along, arc, region, np.minimum(d_free, 1), np.minimum(d_held, 1), np.minimum(seam_d, 1), s_al,
                        up_, kneef, seat, elbow, pit, cback, innr, hipw, sidez, lowleg, lay.astype(float), np.minimum(d_hem, 1), np.clip(fold_sh, -1.5, 1.5), fold_bd, np.clip(bt_v, -0.1, 0.1), np.clip(bb_v, -0.1, 0.1)], 1)], 1).astype(np.float32)
    K_ = F.shape[1]
    # rasterise into the albedo's UV layout
    uvl = me.uv_layers.active.data; me.calc_loop_triangles()
    acc = np.zeros((S, S, K_), np.float32); cov = np.zeros((S, S), bool)
    for t in me.loop_triangles:
      uv = np.array([uvl[l].uv[:] for l in t.loops]) * S; vi = list(t.vertices)
      x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
      x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
      if x1 < x0 or y1 < y0: continue
      xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
      a, b, c = uv; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
      if abs(den) < 1e-12: continue
      l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den; l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den; l2 = 1 - l0 - l1
      m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
      if not m.any(): continue
      acc[(ys[m] - 0.5).astype(int), (xs[m] - 0.5).astype(int)] = l0[m, None] * F[vi[0]] + l1[m, None] * F[vi[1]] + l2[m, None] * F[vi[2]]
      cov[(ys[m] - 0.5).astype(int), (xs[m] - 0.5).astype(int)] = True
    T = acc[cov]; rgb = Al[cov, :3].copy(); Pp, Np, Gp = T[:, 0:3], T[:, 3:6], T[:, 6:9]
    (al_, arc_, reg_, dfree, dheld, dseam, sal, upf, knf, sea, elb, pt, cbk, inn, hpw, sdz, lwl, lay_, dhem, fsh, fbd, bt_, bb_) = (T[:, 9 + k] for k in range(23))
    lum = rgb @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    # texel size: world mm per texel (from the UV area of the garment vs its surface area)
    area = sum(p.area for p in me.polygons) * float(np.mean(Mw.to_scale())) ** 2; mm_tx = math.sqrt(area / max(1, cov.sum())) * 1000
    rep['texel_mm'] = round(mm_tx, 2); rough = np.full(len(T), 0.86, np.float32)
    if LAYER and 'ct' in LY:
      # the cut follows mesh faces, the colour line the texture: within 4 cm of the hem, texels on the wrong side of
      # the cut take their own layer's dye (shifted, so the weave and dye variation stay)
      ct_, cl_ = LY["ct"].astype(np.float32), LY["cl"].astype(np.float32); nh = dhem < 0.04
      to_t = nh & (lay_ > 0.5) & (np.linalg.norm(rgb - cl_, axis=1) < np.linalg.norm(rgb - ct_, axis=1))
      to_l = nh & (lay_ < 0.5) & (np.linalg.norm(rgb - ct_, axis=1) < np.linalg.norm(rgb - cl_, axis=1))
      if E('CLOTH_LAYER_FILL', '1') != '0':
        # 16 Dec (Ama): the scan's waist texels are blurred mixes of both dyes, so a shift by the colour gap left a flat
        # khaki-grey band under her top. Texels near the hem that are not clearly their own layer's dye are refilled
        # from that layer's clean cloth (push-pull over the texture, each layer from its own texels only).
        gap_ = float(np.linalg.norm(ct_ - cl_)); dT = np.linalg.norm(rgb - ct_, axis=1); dL = np.linalg.norm(rgb - cl_, axis=1)
        bad_t = nh & (lay_ > 0.5) & (dT > 0.45 * gap_); bad_l = (dhem < float(E('CLOTH_LAYER_FILL_CM', '9')) / 100) & (lay_ < 0.5) & ((dL > 0.45 * gap_) | (dT < 1.2 * dL) | (rgb.mean(1) > np.mean(cl_) + 0.6 * max(1e-3, abs(float(np.mean(ct_) - np.mean(cl_))))))   # the scan's top bled light teeth 6-8 cm down the denim
        def _pp(c, w):
          if min(w.shape) <= 2 or w.min() > 0: return c / np.maximum(w, 1e-6)[..., None]
          h2, w2 = (w.shape[0] + 1) // 2, (w.shape[1] + 1) // 2
          pc = np.zeros((h2 * 2, w2 * 2, 3), np.float32); pw = np.zeros((h2 * 2, w2 * 2), np.float32)
          pc[:c.shape[0], :c.shape[1]] = c; pw[:w.shape[0], :w.shape[1]] = w
          lo = _pp(pc.reshape(h2, 2, w2, 2, 3).sum((1, 3)), pw.reshape(h2, 2, w2, 2).sum((1, 3)))
          yy = np.clip((np.arange(w.shape[0]) + 0.5) / 2 - 0.5, 0, h2 - 1); xx = np.clip((np.arange(w.shape[1]) + 0.5) / 2 - 0.5, 0, w2 - 1)
          y0 = np.floor(yy).astype(int); x0 = np.floor(xx).astype(int); y1 = np.minimum(y0 + 1, h2 - 1); x1 = np.minimum(x0 + 1, w2 - 1)
          fy = (yy - y0)[:, None, None]; fx = (xx - x0)[None, :, None]
          up = (lo[y0][:, x0] * (1 - fx) + lo[y0][:, x1] * fx) * (1 - fy) + (lo[y1][:, x0] * (1 - fx) + lo[y1][:, x1] * fx) * fy
          return np.where((w > 0)[..., None], c / np.maximum(w, 1e-6)[..., None], up)
        for lm_, bad_ in ((lay_ > 0.5, bad_t), (lay_ < 0.5, bad_l)):
          if not bad_.any(): continue
          wv_ = (lm_ & ~bad_).astype(np.float32); I_ = np.zeros(cov.shape + (3,), np.float32); Wm = np.zeros(cov.shape, np.float32)
          I_[cov] = rgb * wv_[:, None]; Wm[cov] = wv_
          rgb[bad_] = _pp(I_, Wm)[cov][bad_]
        rep['layer_fill'] = {'tunic': int(bad_t.sum()), 'trousers': int(bad_l.sum())}
      else:
        rgb[to_t] += ct_ - cl_; rgb[to_l] += cl_ - ct_
      # contact shadow: the hem shades the trousers just below it (darkest at the hem, gone by 2.5 cm); the underlap
      # samples the hem's own texel, so it reads as trousers in the tunic's shadow
      sh = (lay_ < 0.5) * np.exp(-dhem / 0.008) * (dhem < 0.025)
      rgb *= (1 - 0.38 * sh)[:, None]; rep['layer_texels'] = {'recoloured': int(to_t.sum() + to_l.sum()), 'shadow': int((sh > 0.1).sum())}
    if (BELT or BLOUSE or LEATH) and hasB:
      # BELT_CLEAN: the scan's belt edge is a saw of texels (dye bled both ways); within 4 cm of each edge every texel is
      # judged belt-like or cloth-like by its colour and moved to the side of the smooth edge curve it belongs on, as a
      # shift (the leather's grain and the weave stay); then a burnished, stitched edge: 1.2 mm darker (x0.75), 1.2 to
      # 2.5 mm a little lighter. With BLOUSE, the overhang's shadow on the belt's top 6 mm and a crease line in the cloth
      # just above it.
      rgb0_ = rgb.copy(); cbt = np.asarray(BT['belt'], np.float32); csd = np.where((bt_ < bb_)[:, None], np.asarray(BT['above'], np.float32), np.asarray(BT['below'], np.float32))
      tw_ = reg_ < 0.5; inb = (bt_ > 0) & (bb_ > 0)
      dB = np.linalg.norm(rgb - cbt, axis=1); dC = np.linalg.norm(rgb - csd, axis=1); nr = tw_ & (np.minimum(np.abs(bt_), np.abs(bb_)) < 0.04)
      to_b = nr & inb & (dC < dB); to_c = nr & ~inb & (dB < dC)
      if BELT:
        # as a share along the cloth-to-belt colour line, so the paint's own soft (mixed) texels move by their share
        # and leave no light or dark fringe; the new edge gets its own 0.6 mm soft step
        dl = cbt - csd; a_ = np.clip(((rgb - csd) * dl).sum(1) / np.maximum((dl * dl).sum(1), 1e-6), 0, 1)
        sd_ = np.where(inb, np.minimum(bt_, bb_), -np.minimum(np.abs(bt_), np.abs(bb_)))
        at_ = np.clip(0.5 + sd_ / 0.0012, 0, 1)
        # the paint's soft outline round the old teeth sits off that line (darker, greyer strokes): within the 4 cm,
        # what is left off the line is capped at 0.015, so the ghost teeth go and the fine grain stays
        rs = rgb - (csd + a_[:, None] * dl); rn = np.linalg.norm(rs, axis=1); kr = nr & (rn > 0.015)
        rgb[kr] -= rs[kr] * (1 - 0.015 / rn[kr])[:, None]
        rgb[nr] += (at_[nr] - a_[nr])[:, None] * dl[nr]
        e_ = np.where(inb & tw_, np.minimum(bt_, bb_), 9.0)
        rgb *= np.where(e_ < 0.0012, 0.75, np.where(e_ < 0.0025, 1.08, 1.0))[:, None]
        rep['belt_texels'] = {'to_belt': int(to_b.sum()), 'to_cloth': int(to_c.sum()), 'edge': int((e_ < 0.0025).sum())}
      if BLOUSE:
        sb = tw_ * inb * np.exp(-np.maximum(bt_, 0) / 0.006); cr = tw_ * (bt_ < 0) * np.exp(-((-bt_ - 0.004) / 0.002) ** 2)
        rgb *= (1 - 0.40 * sb - 0.30 * cr)[:, None]; rep['blouse_texels'] = {'shadow': int((sb > 0.2).sum()), 'crease': int((cr > 0.3).sum())}
      if LEATH:
        # BELT_LEATHER: the belt as worked leather, not dyed cloth. Pebbled grain (0.9 mm) and a slow mottle (2.5 cm); a
        # saddle stitch 3 mm in from each edge (4 mm stitches, thread a little lighter than the leather, a dark hole at
        # each end); soft creases across the strap every 3-4 cm where it bends round the waist, deeper at the sides;
        # the edges and the front rubbed lighter and drier (hands, the table's edge), and scuffs. Roughness 0.62, 0.7
        # where worn. Kept free of the weave, slubs, fade and sweat laid on cloth later (leather has none of those).
        lm_ = tw_ & inb; e2_ = np.minimum(bt_, bb_); hb_ = np.maximum(bt_ + bb_, 0.01)
        ang_ = np.arctan2(Pp[:, 0], -(Pp[:, 1] - pel[1])); rr_ = np.hypot(Pp[:, 0], Pp[:, 1] - pel[1]); s_ = ang_ * np.median(rr_[lm_]) if lm_.any() else ang_ * 0.15
        grain = vnoise(Pp / 0.0009 + 2.2); grain = (grain - 0.5) * 2; mot = fbm(Pp / 0.025 + 9.1) - 0.5
        kl = 1 + 0.06 * grain + 0.14 * mot
        cph = (s_ / 0.035 + 0.6 * fbm(Pp / 0.05 + 1.7)) % 1.0; side_ = np.abs(np.sin(ang_))
        crease = np.exp(-((cph - 0.5) / 0.05) ** 2) * np.clip(e2_ / 0.008, 0, 1) * (0.35 + 0.65 * side_) * (fbm(Pp / 0.03 + 5.5) > 0.42)
        kl *= 1 - 0.16 * crease
        rub = np.clip(1 - e2_ / 0.004, 0, 1) * (0.5 + 0.5 * fbm(Pp / 0.008 + 3.3)) + 0.35 * np.clip(np.cos(ang_), 0, 1) * np.clip(fbm(Pp / 0.012 + 7.7) - 0.45, 0, 1) * 4
        scuff = np.clip((fbm(Pp / 0.006 + 4.4) - 0.68) / 0.1, 0, 1)
        rub = np.clip(rub + 0.6 * scuff, 0, 1)
        wl_ = cbt * 1.45; worn = 0.75 * wl_ + 0.25 * float(wl_.mean())   # rubbed leather: lighter, a little greyer
        lc = rgb * kl[:, None]; lc = lc * (1 - 0.45 * rub[:, None]) + worn[None, :] * (0.45 * rub[:, None])
        # stitches: rows 3 mm in, dashes along the strap, one row offset by half a stitch
        dsr = np.minimum(np.abs(bt_ - 0.003), np.abs(bb_ - 0.003)); row_ = dsr < 0.00055
        ph = (s_ / 0.004 + np.where(bt_ < bb_, 0.0, 0.5)) % 1.0; on_ = row_ & (ph < 0.62)
        hole = (dsr < 0.0007) & ((np.abs(ph - 0.66) < 0.05) | (ph > 0.96))
        thread = np.clip(cbt * 1.5 + 0.03, 0, 1)   # waxed linen, a shade lighter than the leather
        lc[on_] = thread * (0.9 + 0.1 * grain[on_, None]) * (1 - 0.25 * np.clip(1 - np.abs(ph[on_, None] - 0.31) / 0.31, 0, 1) ** 4)
        lc[hole & ~on_] *= 0.45
        rgb[lm_] = lc[lm_]; rough[lm_] = 0.62 + 0.08 * rub[lm_]
        rgbL = rgb.copy(); roughL = rough.copy()
        rep['belt_leather_texels'] = {'leather': int(lm_.sum()), 'stitch': int((on_ & lm_).sum()), 'crease': int(((crease > 0.4) & lm_).sum()), 'rubbed': int(((rub > 0.4) & lm_).sum())}
      # the texels just outside the faces (island gutters) still hold the old teeth and get blended in when the texture
      # is filtered: the change is spread 3 texels out past the islands, as for the roughness map
      Dl = np.zeros((S, S, 3), np.float32); Dl[cov] = rgb - rgb0_; hasD = cov.copy()
      for _ in range(3):
        sa = np.zeros_like(Dl); sc = np.zeros((S, S), np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): sa += np.roll(Dl, (dy, dx), (0, 1)); sc += np.roll(hasD, (dy, dx), (0, 1))
        nw = ~hasD & (sc > 0); Dl[nw] = sa[nw] / sc[nw, None]; hasD |= nw
      gut = hasD & ~cov
    if TFOLDS:
      # fold shading in the albedo: valleys hold shadow and dust, crests catch light and fade; a figure seen at 60-120 px
      # reads its folds from this more than from the geometry (CLOTH_TORSO_FOLDS_SHADE (0.32) at the valley floor: a soft
      # shadow across the valley and a narrow dark crease in its floor, the line that reads at 60-120 px)
      ksh = float(E('CLOTH_TORSO_FOLDS_SHADE', '0.32')); val = np.clip(-fsh, 0, 1); cre = np.clip(fsh, 0, 1)
      rgb *= (1 - ksh * (0.2 * val + 0.8 * val ** 4) + 0.25 * ksh * cre)[:, None]; rep['fold_shade_texels'] = {'valley': int((val > 0.3).sum()), 'crest': int((cre > 0.3).sum())}
      if TFIELD:
        # broad tone: the valley's whole width a shade darker (CLOTH_TORSO_FIELD_SHADE, 0.30 at its middle), the crest's
        # a little lighter (a third of that), eased so there is no edge to alias; the crease above stays on top
        kf = float(E('CLOTH_TORSO_FIELD_SHADE', '0.30')); bv_ = np.clip(fbd, 0, 1); bc_ = np.clip(-fbd, 0, 1)
        bv_ = bv_ * bv_ * (3 - 2 * bv_); bc_ = bc_ * bc_ * (3 - 2 * bc_)
        rgb *= (1 - kf * bv_ + kf / 3 * bc_)[:, None]; rep['fold_field_texels'] = {'valley': int((bv_ > 0.3).sum()), 'crest': int((bc_ > 0.3).sum())}
    if BUILD:
      # yarn at real scale: slubs (thicker, lighter runs 15-60 mm long along the grain, 1-2 mm across), heather (2 mm)
      Gp = Gp / (np.linalg.norm(Gp, axis=1, keepdims=True) + 1e-9); Xp = np.cross(Np, Gp); Xp /= np.linalg.norm(Xp, axis=1, keepdims=True) + 1e-9
      u_ = (Pp * Gp).sum(1); v_ = (Pp * Xp).sum(1); w_ = (Pp * Np).sum(1)
      slub = vnoise(np.stack([u_ / 0.03, v_ / 0.0016, w_ / 0.002], 1)); slub = np.clip((slub - 0.62) / 0.38, 0, 1)
      heat = vnoise(Pp / 0.002 + 5.5) - 0.5; weft = vnoise(np.stack([v_ / 0.04, u_ / 0.0015, w_ / 0.002], 1)) - 0.5
      k_w = 1 + 0.10 * slub + 0.05 * heat + 0.035 * weft
      if mm_tx < 0.9:   # a weave pattern only where a texel can hold it
        per = 0.0011 if WEAVE == 'plain' else 0.0009
        k_w += 0.03 * (np.sign(np.sin(2 * np.pi * u_ / per)) * np.sign(np.sin(2 * np.pi * (v_ + (u_ if WEAVE == 'twill' else 0)) / per)))
      rgb *= k_w[:, None]; rough += 0.04 * (heat + 0.5 * weft)
      # seams: sunken line (1 mm), puckered allowance (1.5-5 mm, a ripple along it), stitch line at 4 mm
      ds = dseam * 1000; dash_p, duty, toff = ((6.0, 0.55, 4.5) if STITCH == 'hand' else (2.6, 0.7, 3.5))
      jit = (vnoise(np.stack([sal / 0.02, ds / 50, Pp[:, 0] / 0.05], 1)) - 0.5) * (0.35 if STITCH == 'hand' else 0.05)
      dash = np.mod(sal * 1000 / dash_p + jit, 1) < duty
      groove = np.exp(-(ds / 0.8) ** 2); puck = np.clip(1 - np.abs(ds - 3.0) / 2.2, 0, 1) * (0.5 + 0.5 * np.sin(sal * 1000 / 7.0 * 2 * np.pi))
      stitch = (np.abs(ds - toff) < (0.45 if STITCH == 'hand' else 0.35)) & dash
      rgb *= (1 - 0.30 * groove - 0.06 * puck + 0.05 * np.clip(1 - np.abs(ds - 2) / 2, 0, 1))[:, None]
      # era thread is undyed linen or the same dye: a little lighter than the cloth, half sunk into the weave
      thread = np.clip(rgb * 0.78 + 0.09, 0, 1) if STITCH == 'hand' else np.clip(rgb * 0.85 + 0.06, 0, 1); tb = 0.55
      rgb = np.where(stitch[:, None], rgb * (1 - tb) + thread * tb, rgb); rough += 0.05 * groove - 0.04 * stitch
      # turned hems on every edge: folded edge (0-1.5 mm, worn lighter), hem stitch at 10 mm, fold shadow at 16 mm
      de = np.minimum(dfree, dheld) * 1000; arc_al = arc_ * 1000
      hdash = np.mod(arc_al / dash_p + (vnoise(np.stack([arc_ / 0.03, de / 30, Pp[:, 2] / 0.05], 1)) - 0.5) * (0.35 if STITCH == 'hand' else 0.05), 1) < duty
      hst = (np.abs(de - 10) < 0.45) & hdash
      rgb *= (1 + 0.07 * np.clip(1 - de / 1.5, 0, 1) - 0.12 * np.exp(-((de - 16) / 0.9) ** 2) + 0.04 * np.clip(1 - np.abs(de - 13) / 3, 0, 1))[:, None]
      rgb = np.where(hst[:, None], rgb * (1 - tb) + thread * tb, rgb)
      rep['seam_texels'] = int((ds < 1.0).sum()); rep['stitch_texels'] = int(stitch.sum() + hst.sum())
    if WEAR:
      a = WAMT; mot = fbm(Pp / 0.05 + 2.2); spec_ = vnoise(Pp / 0.0012 + 9.1)
      fade = np.clip(0.55 * upf + 0.45 * knf + 0.35 * sea + 0.3 * elb + 0.25 * np.clip(1 - np.minimum(dfree, dheld) / 0.02, 0, 1), 0, 1) * (0.6 + 0.6 * mot) * a
      rgb = rgb * (1 - 0.22 * fade[:, None]) + (lum[:, None] * 1.12 + 0.02) * 0.22 * fade[:, None]
      pill = np.clip(0.8 * sdz + 0.8 * inn + 0.6 * sea + 0.4 * elb, 0, 1) * a; dots = (spec_ > 0.93 - 0.08 * pill) & (pill > 0.15)
      rgb = np.where(dots[:, None], np.clip(rgb * 1.08 + 0.03, 0, 1), rgb); rough += 0.06 * pill + 0.05 * dots
      sweat = np.clip(1.0 * pt + 0.7 * cbk + 0.6 * np.clip(1 - dheld / 0.03, 0, 1) * (Pp[:, 2] > sp3[2]), 0, 1) * a
      tide = np.clip(sweat * (0.7 + 0.6 * fbm(Pp / 0.02 + 4.4)) - 0.35, 0, 1); ring_ = np.exp(-((tide - 0.08) / 0.05) ** 2) * (tide > 0)
      rgb = rgb * (1 - 0.20 * tide[:, None] * np.array((1, 1.04, 1.18))) * (1 - 0.06 * ring_[:, None]); rough -= 0.05 * tide
      dirt = np.clip(0.9 * np.clip(1 - dfree / 0.045, 0, 1) + 0.6 * sea + 0.7 * knf + 0.5 * hpw + 0.8 * lwl, 0, 1) * (0.4 + 0.8 * fbm(Pp / 0.015 + 8.8)) * a
      earth = np.array((0.52, 0.43, 0.33), np.float32)
      rgb = rgb * (1 - 0.35 * dirt[:, None]) + rgb * earth * 0.35 * dirt[:, None]; rough += 0.04 * dirt
      rep['wear_texels'] = {'fade': int((fade > 0.2).sum()), 'pill': int(dots.sum()), 'sweat': int((tide > 0.05).sum()), 'dirt': int((dirt > 0.25).sum())}
    if LEATH and hasB: rgb[lm_] = rgbL[lm_]; rough[lm_] = roughL[lm_]
    Al[cov, :3] = np.clip(rgb, 0, 1)
    if (BELT or BLOUSE or LEATH) and hasB: Al[gut, :3] = np.clip(Al[gut, :3] + Dl[gut], 0, 1); rep['belt_gutter_texels'] = int(gut.sum())
    aim.pixels.foreach_set(Al.ravel()); aim.pack()
  if BUILD or WEAR:
    # cloth roughness map (glTF metallicRoughness: G = roughness)
    R = np.zeros((S, S), np.float32); R[cov] = np.clip(rough, 0.6, 0.98)
    for _ in range(4):   # spread past the islands
      z = R == 0; sa = np.zeros_like(R); sc = np.zeros_like(R)
      for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): sa += np.roll(R, (dy, dx), (0, 1)); sc += np.roll(R > 0, (dy, dx), (0, 1))
      R = np.where(z & (sc > 0), sa / np.maximum(sc, 1), R)
    R[R == 0] = 0.86
    rim = bpy.data.images.new('cloth_real_mr', S, S, alpha=False); rim.colorspace_settings.name = 'Non-Color'
    MR = np.ones((S, S, 4), np.float32); MR[..., 1] = R; MR[..., 2] = 0; rim.pixels.foreach_set(MR.ravel()); rim.pack()
    rn = nt.nodes.new('ShaderNodeTexImage'); rn.image = rim; spn = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(rn.outputs['Color'], spn.inputs[0]); nt.links.new(spn.outputs['Green'], bs.inputs['Roughness']); nt.links.new(spn.outputs['Blue'], bs.inputs['Metallic'])
  # ---- WEAR: loose threads at the free hems (thin cord, a gravity curl), skinned like the cloth they hang from
  if WEAR and free.any():
    fv = np.where(free)[0]; nth = int(min(24, 4 + len(fv) // 25)); pick = rng.choice(fv, nth, replace=False)
    tb = bmesh.new(); tw = []
    for vi in pick:
      p0 = P[vi]; o = N[vi]; L = rng.uniform(0.008, 0.028); dn = -UP * 0.8 + o * 0.3 + rng.normal(0, 0.25, 3); dn /= np.linalg.norm(dn)
      pts = [p0 + dn * L * s + o * 0.0008 + np.array((0, 0, -1.0)) * 0.3 * L * s * s + np.cross(dn, o) * 0.002 * math.sin(s * 5 + vi) for s in np.linspace(0, 1, 6)]
      rings = []
      for i, q in enumerate(pts):
        tdir = pts[min(i + 1, 5)] - pts[max(i - 1, 0)]; tdir /= np.linalg.norm(tdir) + 1e-9; e1 = np.cross(tdir, o); e1 /= np.linalg.norm(e1) + 1e-9; e2 = np.cross(tdir, e1)
        rr = 0.00035 * (1 - 0.6 * i / 5); rings.append([tb.verts.new(Mi @ Vector(q + rr * (math.cos(k * math.pi / 2) * e1 + math.sin(k * math.pi / 2) * e2))) for k in range(4)])
        tw.extend([vi] * 4)
      for i in range(5):
        for k in range(4): tb.faces.new((rings[i][k], rings[i][(k + 1) % 4], rings[i + 1][(k + 1) % 4], rings[i + 1][k]))
    tm = bpy.data.meshes.new('cloth_threads'); tb.to_mesh(tm); tb.free()
    to = bpy.data.objects.new('cloth_threads', tm); bpy.context.scene.collection.objects.link(to); to.matrix_world = Mw.copy()
    tm.materials.append(me.materials[0])
    uvt = tm.uv_layers.new(name='UVMap'); src_uv = {}
    for p in me.polygons:
      for li in p.loop_indices: src_uv[me.loops[li].vertex_index] = me.uv_layers.active.data[li].uv[:]
    for p in tm.polygons:
      for li in p.loop_indices: uvt.data[li].uv = src_uv.get(tw[tm.loops[li].vertex_index], (0.5, 0.5))
    for nm in names: to.vertex_groups.new(name=nm)
    for i, vi in enumerate(tw):
      for gg in me.vertices[vi].groups: to.vertex_groups[gg.group].add([i], gg.weight, 'REPLACE')
    to.parent = g.parent; to.matrix_parent_inverse = g.matrix_parent_inverse.copy(); to.matrix_world = g.matrix_world.copy()
    md = to.modifiers.new('Armature', 'ARMATURE'); md.object = arm; tot['threads'] += nth
  # ---- HEM_FOLD: a cut sleeve or trouser end is a single sheet with no thickness, so seen near the end it reads as
  # paper. A real hem is the cloth turned under and stitched: at the free end of each limb piece the edge rolls over
  # (CLOTH_HEM_FOLD_THICK_MM, 2.2, the two layers' thickness, less where the skin is closer) and the turned-under
  # layer runs back up the inside for CLOTH_HEM_FOLD_MM (12), past the hem stitch BUILD paints at 10 mm. The new
  # strip shares the edge's skin weights and maps onto the cloth's own hem band in UV (mirrored), so the inside shows
  # the same weave and stitch. CLOTH_HEM_FOLD_ON (arm,leg) picks the ends; with CLOTH_CLEAN_ENDS the skipped ends
  # (CLOTH_ENDS_SKIP, e.g. Ama's puff sleeves, which have a gathered edge) are left as they are.
  if HEMF and free.any():
    on = E('CLOTH_HEM_FOLD_ON', 'arm,leg').split(','); skip_ = E('CLOTH_ENDS_SKIP', '').split(',') if ENDS else []
    HD = float(E('CLOTH_HEM_FOLD_MM', '12')) / 1000; TH = float(E('CLOTH_HEM_FOLD_THICK_MM', '2.2')) / 1000
    fm = np.zeros(n, bool)
    for r_, kind in ((1, 'arm'), (2, 'leg')):
      if kind not in on or (kind in skip_ and not E('CLOTH_HEM_FOLD_GATHER')): continue   # GATHER: fold skipped (gathered) ends too
      for sd in 'lr':
        m = (region == r_) & (side == sd)
        if m.sum() < 30: continue
        fm |= m & free & (along > np.percentile(along[m], 60))
    hb = bmesh.new(); hb.from_mesh(me); hb.verts.ensure_lookup_table(); hb.verts.index_update(); hb.normal_update()
    huv = hb.loops.layers.uv.active; hdl = hb.verts.layers.deform.active; M3 = Mw.to_3x3(); HV = list(hb.verts)
    Pn = np.array([(Mw @ v.co)[:] for v in hb.verts]); Nn = np.array([(M3 @ v.normal).normalized()[:] for v in hb.verts])
    hed = [e for e in hb.edges if e.is_boundary and fm[e.verts[0].index] and fm[e.verts[1].index]]
    rows = {}; thin = [0]
    def hrows(i):   # three rows per edge vertex: the roll (apex), under the edge, back up the inside
      if i in rows: return rows[i]
      p = Pn[i]; nn = Nn[i]; ax = AX[i] - (AX[i] @ nn) * nn; ax /= np.linalg.norm(ax) + 1e-12
      th_ = TH; hit = body_bvh.ray_cast(Vector(p - nn * 0.0002), Vector(-nn), 0.02)
      if hit[0] is not None:
        gap = (Vector(p) - hit[0]).length
        if gap < TH + 0.0008: th_ = max(0.0006, gap - 0.0008); thin[0] += 1
      Q = [p + ax * 0.55 * th_ - nn * 0.5 * th_, p - nn * th_, p - nn * th_ - ax * HD]
      vs = []
      for q in Q:
        nv_ = hb.verts.new(Mi @ Vector(q))
        if hdl is not None:
          for gi, wt in HV[i][hdl].items(): nv_[hdl][gi] = wt
        vs.append(nv_)
      rows[i] = (vs, ax); return rows[i]
    nfold = 0
    for e in hed:
      a, b = e.verts; lf = e.link_faces[0]; la = next(l for l in lf.loops if l.vert is a); lb = next(l for l in lf.loops if l.vert is b)
      if la.link_loop_next.vert is not b: a, b, la, lb = b, a, lb, la   # the cloth face runs a -> b, so the strip runs b -> a
      (ra, axa), (rb, axb) = hrows(a.index), hrows(b.index)
      # UV: run back from the edge into the cloth's hem band, at the cloth's own UV scale (from the face's far vertex)
      def uvdir(l, ax):
        u0 = np.array(l[huv].uv[:]); best = None
        for l2 in lf.loops:
          dd = (Pn[l2.vert.index] - Pn[l.vert.index]) @ (-ax)
          if dd > 0.0008 and (best is None or dd > best[0]): best = (dd, np.array(l2[huv].uv[:]))
        g_ = (best[1] - u0) / best[0] if best is not None else np.zeros(2)
        return [u0 + g_ * d for d in (0.0005, 0.0015, HD)]
      ua, ub = uvdir(la, axa), uvdir(lb, axb)
      quads = [((b, a, ra[0], rb[0]), (lb[huv].uv[:], la[huv].uv[:], ua[0], ub[0])),
               ((rb[0], ra[0], ra[1], rb[1]), (ub[0], ua[0], ua[1], ub[1])),
               ((rb[1], ra[1], ra[2], rb[2]), (ub[1], ua[1], ua[2], ub[2]))]
      for vv, uu in quads:
        try: nf = hb.faces.new(vv)
        except ValueError: continue
        nf.material_index = lf.material_index; nf.smooth = lf.smooth; nfold += 1
        for l_, u_ in zip(nf.loops, uu): l_[huv].uv = tuple(u_)
    hb.to_mesh(me); hb.free(); me.update()
    rep.setdefault('hem_fold', []).append({'edge_verts': int(fm.sum()), 'edges': len(hed), 'faces': nfold, 'thinned_to_skin': thin[0]})
  # ---- BUCKLE: a buckle of our own on the belt (the "cairn" buckle): a cast bronze frame a little narrower at the top
  # than the foot, its sides gently bowed and a small dip at the top centre, like a stone set on a cairn; a round bar
  # near its left side; an iron prong over the strap; the strap's free end (with three punched holes and a rounded tip)
  # running on past it, held by a leather keeper. Sized from the belt (the frame's foot is 95 % of the belt's height
  # wide), set CLOTH_BUCKLE_DEG (8) off the centre front, curved to the waist, and skinned with the weights of the
  # cloth under it. A separate mesh (belt_buckle) with its own materials, so the cloth's maps are left alone.
  if BUCK and not hasB: rep['buckle'] = {'skipped': 'no belt'}
  if BUCK and hasB:
    from mathutils.kdtree import KDTree
    Pf = np.array([(Mw @ v.co)[:] for v in me.vertices])[:n]
    band = (bt_v > 0.004) & (bb_v > 0.004) & (region != 1)
    angv = np.arctan2(Pf[:, 0], -(Pf[:, 1] - pel[1])); rrv = np.hypot(Pf[:, 0], Pf[:, 1] - pel[1])
    NS = 72; secb = ((angv + np.pi) / (2 * np.pi) * NS).astype(int) % NS; Rs_ = np.full(NS, np.nan)
    for kk in range(NS):
      mk = band & (secb == kk)
      if mk.sum() >= 2: Rs_[kk] = np.percentile(rrv[mk], 80)
    okr = ~np.isnan(Rs_); Rs_ = np.interp(np.arange(NS), np.flatnonzero(okr), Rs_[okr], period=NS)
    for _ in range(2): Rs_ = 0.25 * np.roll(Rs_, 1) + 0.5 * Rs_ + 0.25 * np.roll(Rs_, -1)
    Rat = lambda a: np.interp((np.asarray(a) + np.pi) / (2 * np.pi) * NS - 0.5, np.arange(-1, NS + 1), np.r_[Rs_[-1], Rs_, Rs_[0]], period=None)
    th0 = math.radians(float(E('CLOTH_BUCKLE_DEG', '8')))
    zt0 = float(BT['cur'](BT['top'], np.array([th0]))[0]); zb0 = float(BT['cur'](BT['bot'], np.array([th0]))[0]); hb = zt0 - zb0; zc = 0.5 * (zt0 + zb0)
    R0 = float(Rat(th0)); Vs, Fs, Ms = [], [], []
    def wpt(u, v, w, follow=False):   # u along the waist (m of arc), v up, w out from the strap's face
      a = th0 + u / R0; R = float(Rat(a)) if follow else R0
      return (math.sin(a) * (R + w), pel[1] - math.cos(a) * (R + w), zc + v)
    def add(vs, fs, mat):
      o_ = len(Vs); Vs.extend(vs); Fs.extend([tuple(i + o_ for i in f_) for f_ in fs]); Ms.extend([mat] * len(fs))
    def tube(path, rad_a, rad_b, w0, closed, mat, seg=10, taper=None):   # path in (u, v); cross-section: a in-plane, b out of it
      path = np.asarray(path, float); K = len(path); vs = []; fs = []
      for i in range(K):
        t_ = path[(i + 1) % K] - path[i - 1] if closed else path[min(i + 1, K - 1)] - path[max(i - 1, 0)]
        t_ /= np.linalg.norm(t_) + 1e-12; nrm = np.array((-t_[1], t_[0])); sc_ = 1.0 if taper is None else taper[i]
        for j in range(seg):
          ph_ = 2 * np.pi * j / seg; d_ = nrm * math.cos(ph_) * rad_a * sc_
          vs.append(wpt(path[i, 0] + d_[0], path[i, 1] + d_[1], w0 + math.sin(ph_) * rad_b * sc_))
      for i in range(K if closed else K - 1):
        i2 = (i + 1) % K
        for j in range(seg): fs.append((i * seg + j, i * seg + (j + 1) % seg, i2 * seg + (j + 1) % seg, i2 * seg + j))
      if not closed:
        vs.append(wpt(path[0, 0], path[0, 1], w0)); vs.append(wpt(path[-1, 0], path[-1, 1], w0)); c0, c1 = len(vs) - 2, len(vs) - 1
        for j in range(seg): fs.append(((j + 1) % seg, j, c0)); fs.append(((K - 1) * seg + j, (K - 1) * seg + (j + 1) % seg, c1))
      add(vs, fs, mat)
    def slab(outline, w0, w1, mat, follow=True):   # a flat piece of leather: outline (closed, in u v), from w0 to w1
      ol = np.asarray(outline, float); K = len(ol); c_ = ol.mean(0); vs = [wpt(*p, w1, follow) for p in ol] + [wpt(*p, w0, follow) for p in ol] + [wpt(*c_, w1, follow), wpt(*c_, w0, follow)]
      fs = [(i, (i + 1) % K, 2 * K) for i in range(K)] + [((i + 1) % K + K, i + K, 2 * K + 1) for i in range(K)]
      fs += [(i, i + K, (i + 1) % K + K, (i + 1) % K) for i in range(K)]
      add(vs, fs, mat)
    def ribbon(u0, u1, hfun, w0, w1, mat, nu=24, nv=4):   # a strip of leather following the waist: columns along u
      us = np.linspace(u0, u1, nu); vs = []; fs = []
      for u in us:
        h = hfun(u)
        for w in (w1, w0):
          for j in range(nv + 1): vs.append(wpt(u, -h + 2 * h * j / nv, w, True))
      C = 2 * (nv + 1); top = lambda i, j: i * C + j; bot = lambda i, j: i * C + nv + 1 + j
      for i in range(nu - 1):
        for j in range(nv):
          fs.append((top(i, j), top(i + 1, j), top(i + 1, j + 1), top(i, j + 1))); fs.append((bot(i, j + 1), bot(i + 1, j + 1), bot(i + 1, j), bot(i, j)))
        fs.append((bot(i, 0), bot(i + 1, 0), top(i + 1, 0), top(i, 0))); fs.append((top(i, nv), top(i + 1, nv), bot(i + 1, nv), bot(i, nv)))
      for i, sg in ((0, 1), (nu - 1, -1)):
        for j in range(nv): fs.append((top(i, j), top(i, j + 1), bot(i, j + 1), bot(i, j)) if sg > 0 else (bot(i, j), bot(i, j + 1), top(i, j + 1), top(i, j)))
      add(vs, fs, mat)
    def chaikin(p, it=3):
      p = np.asarray(p, float)
      for _ in range(it): q = np.roll(p, -1, 0); p = np.stack([0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q], 1).reshape(-1, 2)
      return p
    Wb = 0.95 * hb; Wt = 0.80 * hb; Hh = 0.5 * hb + 0.004; ub = -0.12 * Wb   # the frame, centred on the buckle point
    fr = [(-Wb / 2, -Hh), (0, -Hh - 0.002), (Wb / 2, -Hh), (Wb / 2 + 0.0025, 0), (Wt / 2, Hh), (0.006, Hh), (0, Hh - 0.0035), (-0.006, Hh), (-Wt / 2, Hh), (-Wb / 2 - 0.0025, 0)]
    # the strap's free end: from under the bar, out past the frame to a rounded tip, 9-11 cm long
    tl = max(0.09, 1.7 * hb); th_ = hb / 2 - 0.004; tip = [(ub + tl - th_ + th_ * math.cos(a), th_ * math.sin(a)) for a in np.linspace(-np.pi / 2, np.pi / 2, 9)]
    x0t = ub + tl - th_; hft = lambda u: th_ if u <= x0t else math.sqrt(max(th_ * th_ - (u - x0t) ** 2, (0.12 * th_) ** 2))
    ribbon(ub, ub + tl, hft, 0.0012, 0.0037, 2, nu=40)
    for hx in (0.018, 0.034, 0.050):   # punched holes, the prong's at the buckle
      hu = ub + tl - hx; hole_ = [(hu + 0.002 * math.cos(a), 0.002 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
      slab(hole_, 0.0036, 0.0041, 3, follow=True)
    n_tng = len(Vs)   # tongue and its holes end here
    ku = Wb / 2 + 0.016; kw = 0.0055; kh = hb / 2 + 0.0015   # the keeper, round strap and tongue
    ribbon(ku - kw, ku + kw, lambda u: kh, 0.0037, 0.0060, 2, nu=4, nv=8)
    n_frm0 = len(Vs)   # frame, bar and prong from here
    tube(chaikin(fr, 3), 0.0024, 0.0017, 0.0058, True, 0)
    tube([(ub, -Hh + 0.001), (ub, Hh - 0.001)], 0.0019, 0.0019, 0.0050, False, 0)
    pr_ = [(ub, 0.0), (ub + 0.5 * (Wb / 2 - ub), 0.0), (Wb / 2 + 0.004, 0.0)]
    tube(pr_, 0.0016, 0.0013, 0.0050, False, 1, 8, taper=[1.0, 0.85, 0.5])
    me_b = bpy.data.meshes.new('belt_buckle'); me_b.from_pydata([tuple(v) for v in Vs], [], Fs); me_b.update()
    me_b.polygons.foreach_set('use_smooth', [m_ < 2 for m_ in Ms]); me_b.polygons.foreach_set('material_index', Ms)   # metal round, leather flat-cut
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    cbelt = [0.8 * lin(float(x)) * w_ for x, w_ in zip(BT['belt'], (1.06, 0.97, 0.86))]   # a touch warmer: flat-lit leather reads grey   # the albedo's pixels are sRGB, a material's colour is linear
    for nm_, col_, met_, ro_ in (('buckle_bronze', (0.36, 0.21, 0.09), 1.0, 0.46), ('buckle_iron', (0.16, 0.15, 0.14), 1.0, 0.6),
                                 ('buckle_leather', tuple(cbelt), 0.0, 0.6), ('buckle_hole', (0.03, 0.02, 0.015), 0.0, 0.9)):
      mm_ = bpy.data.materials.new(nm_); mm_.use_nodes = True; bp_ = mm_.node_tree.nodes['Principled BSDF']
      bp_.inputs['Base Color'].default_value = (*col_, 1); bp_.inputs['Metallic'].default_value = met_; bp_.inputs['Roughness'].default_value = ro_
      me_b.materials.append(mm_)
    ob = bpy.data.objects.new('belt_buckle', me_b); bpy.context.scene.collection.objects.link(ob)
    # skin: each point takes the weights of the nearest belt vertex
    bi_ = np.flatnonzero(band); kd = KDTree(len(bi_))
    for j, i in enumerate(bi_): kd.insert(Pf[i], j)
    kd.balance(); Wv = {}
    for v in me.vertices:
      if v.index < n and band[v.index]: Wv[v.index] = [(names[gg.group], gg.weight) for gg in v.groups]
    for k_i, co_ in enumerate(Vs):
      _, j, _ = kd.find(co_)
      for gname, wt in Wv.get(int(bi_[j]), []):
        (ob.vertex_groups.get(gname) or ob.vertex_groups.new(name=gname)).add([k_i], wt, 'REPLACE')
    if BSWAY:
      # the strap's free end and the frame's foot take a share of the nearest thigh's weights, so they swing a little
      # with the stride: the tongue from nothing at the keeper to CLOTH_BUCKLE_SWAY (0.25) at its tip, the frame's
      # foot a third of that; the keeper stays with the belt
      SW = float(E('CLOTH_BUCKLE_SWAY_MIX', '0.25')); bn_ = [vg.name for vg in body.vertex_groups]; BMw = body.matrix_world
      tp_ = [(BMw @ v.co, {bn_[gg.group]: gg.weight for gg in v.groups if bn_[gg.group].startswith('thigh')}) for v in body.data.vertices]
      tp_ += [(Vector(Pf[v.index]), {names[gg.group]: gg.weight for gg in v.groups if names[gg.group].startswith('thigh')}) for v in me.vertices
              if v.index < n and lay[v.index] != 1]
      tp_ = [(c_, w_) for c_, w_ in tp_ if sum(w_.values()) > 0.3]
      if tp_:
        kt = KDTree(len(tp_))
        for j, (c_, _) in enumerate(tp_): kt.insert(c_, j)
        kt.balance(); nsw = 0; smax = 0.0
        for k_i, co_ in enumerate(Vs):
          if k_i < n_tng:
            q_ = np.array(co_); a_ = math.atan2(q_[0], -(q_[1] - pel[1])); u_k = (a_ - th0) * R0
            sm = SW * float(np.clip((u_k - (ku + kw)) / max(ub + tl - (ku + kw), 0.01), 0, 1)) ** 1.5
          elif k_i >= n_frm0: sm = SW / 3 * float(np.clip((zc - co_[2]) / Hh, 0, 1))
          else: sm = 0.0
          if sm <= 0: continue
          _, j, _ = kt.find(co_); tw_ = tp_[j][1]; ts_ = sum(tw_.values())
          cur = {vg.name: vg.weight(k_i) for vg in ob.vertex_groups if any(e_.group == vg.index for e_ in me_b.vertices[k_i].groups)}
          cs_ = sum(cur.values()) or 1.0; new_ = {g_: (1 - sm) * w_ / cs_ for g_, w_ in cur.items()}
          for g_, w_ in tw_.items(): new_[g_] = new_.get(g_, 0) + sm * w_ / ts_
          for g_, w_ in new_.items(): (ob.vertex_groups.get(g_) or ob.vertex_groups.new(name=g_)).add([k_i], w_, 'REPLACE')
          nsw += 1; smax = max(smax, sm)
        rep['buckle_sway'] = {'verts': nsw, 'mix_max': round(smax, 2)}
      else: rep['buckle_sway'] = {'skipped': 'no thigh weights near the belt'}
    ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted()
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    rep['buckle'] = {'at_deg': round(math.degrees(th0), 1), 'frame_mm': [round(Wb * 1000), round(2 * Hh * 1000)], 'tongue_mm': round(tl * 1000), 'verts': len(Vs), 'faces': len(Fs)}
  tot['verts'] += len(me.vertices); tot['faces'] += len(me.polygons)
rep.update(tot)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_image_format='AUTO')
print('CLOTH_REAL', OUT, json.dumps(rep))
