# Ama's coily hair as real RINGLETS over her scan (20 Dec). 18 Dec scan_fibres.py gave each strand its own random curl
# phase: averaged over thousands of strands that read as straight frizz ("hair like sticker" / fuzz), while her real
# hair (HSRD scan photo) is defined type-3c/4a spirals. Here strands are grouped in ringlets that share one helix
# (fibres/core.ringlets), rooted in depth layers under the scan's hair shell and hanging along it under gravity; the
# shell stays as a dark, matte under-volume pulled in so gaps read as depth. Works on the raw HSRD obj (+ texture) or
# a posed/rigged glb (Head weights then pick the scalp).
#   blender -b -P coil_fibres.py -- SCAN.obj|glb TEX.png|- OUT.blend [--rings 2200] [--per 36] [--shot PREFIX] [--spp 64]
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, TEX, OUT = A[:3]
STY = {}   # --style NAME [--colour C]: hair_styles.json preset (20 Dec tribe); explicit flags still win
if '--style' in A:
  _J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hair_styles.json')))
  _p = _J[A[A.index('--style') + 1]]; _c = _J['colours'][A[A.index('--colour') + 1] if '--colour' in A else 'black']
  STY = {'--coil': _p['coil_r'], '--period': _p['period'], '--spread': _p['spread'], '--per': _p['per'], '--len': _p['len'], '--stray': _p['stray'],
         '--out': _p['out'], '--grav': _p['grav'], '--braid': _p.get('braid', 0), '--flat': _p.get('flat', 0), '--rings-per-m2': _p['rings_per_m2'],
         '--mel': _c['mel'], '--red': _c['red'], '--rand': _c['rand'], '--grey': _c.get('grey', 0), '--mask': 'ref'}
def opt(k, d): return A[A.index(k) + 1] if k in A else (str(STY[k]) if k in STY else d)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'fibres'))
from core import ringlets, to_curves, hair_material, Strands
rng = np.random.default_rng(int(opt('--seed', '5'))); rep = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
if IN.endswith('.obj'):
  bpy.ops.wm.obj_import(filepath=IN, forward_axis='Y', up_axis='Z')
  so = [o for o in bpy.data.objects if o.type == 'MESH'][0]; im = bpy.data.images.load(TEX)
  m = bpy.data.materials.new('scan'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7
  so.data.materials.clear(); so.data.materials.append(m)
else:
  bpy.ops.import_scene.gltf(filepath=IN); so = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(('_scan', '_scan_posed'))), None) or max((o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Icosphere'), key=lambda o: len(o.data.polygons))   # tribe rigs: mesh named <id>
  im = next(n.image for m in so.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
me = so.data; M = np.array(so.matrix_world)
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
me.calc_loop_triangles(); T = np.array([tuple(t.vertices) for t in me.loop_triangles]); TL = np.array([tuple(t.loops) for t in me.loop_triangles])
uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
RES = 2048; sm = im.copy(); sm.scale(RES, RES); px = np.empty(RES * RES * 4, np.float32); sm.pixels.foreach_get(px); px = px.reshape(RES, RES, 4)[..., :3]
fuv = uv[TL].mean(1); fc = px[np.clip((fuv[:, 1] % 1) * (RES - 1), 0, RES - 1).astype(int), np.clip((fuv[:, 0] % 1) * (RES - 1), 0, RES - 1).astype(int)]
mx, mn = fc.max(1), fc.min(1); sat = (mx - mn) / np.maximum(mx, 1e-6); lum = fc @ np.array([0.2126, 0.7152, 0.0722])
C = V[T].mean(1); top = V[:, 2].max(); ax = V[V[:, 2] > top - 0.2][:, :2].mean(0)
# front of the face = mean of skin-coloured faces between chin and brow (hair is near-neutral: sat ~0.05; skin ~0.45)
zone = (C[:, 2] > top - 0.23) & (C[:, 2] < top - 0.1) & (np.linalg.norm(C[:, :2] - ax, axis=1) < 0.15)
skin = zone & (sat > 0.3) & (fc[:, 0] > fc[:, 1]) & (fc[:, 1] > fc[:, 2]) & (lum > 0.05)
if opt('--front', ''):   # rigged rest-pose figures (tribe): front given (e.g. 0,-1); skin = skin-hued faces in the front cone
  fr = np.array([float(x) for x in opt('--front', '').split(',')]); fr /= np.linalg.norm(fr)
  _h = C[:, :2] - ax; _c = (_h @ fr) / np.maximum(np.linalg.norm(_h, axis=1), 1e-6)
  skin = (C[:, 2] > top - 0.27) & (C[:, 2] < top - 0.06) & (np.linalg.norm(_h, axis=1) < 0.15) & (_c > 0.75) & (fc[:, 0] >= fc[:, 1]) & (fc[:, 1] >= fc[:, 2]) & (sat > 0.12)
else:
  fr = C[skin][:, :2].mean(0) - ax; fr /= np.linalg.norm(fr)
fz = np.percentile(C[skin][:, 2], [1, 99]) if skin.sum() > 50 else np.array([top - 0.24, top - 0.07]); rep['front'] = fr.round(3).tolist(); rep['face_z'] = (top - fz).round(3).tolist()
FC = float(opt('--face-cos', '0.62')); FCJ = float(opt('--jaw-cos', '0.8')); FCD = float(opt('--drop-cos', '0.74')) if opt('--jaw-roots', '1') == '1' else FC
def in_face(X, fc=None):   # cone in front of the face, chin to brow (+margins)
  h = X[..., :2] - ax; r = np.linalg.norm(h, axis=-1); c = (h @ fr) / np.maximum(r, 1e-6)
  return ((c > (FC if fc is None else fc)) & (X[..., 2] > fz[0] - 0.03) & (X[..., 2] < fz[1] + 0.012)) | ((c > 0.2) & (X[..., 2] <= fz[0] - 0.03) & (r < 0.11))   # + neck front
head = (C[:, 2] > top - 0.42) & (np.linalg.norm(C[:, :2] - ax, axis=1) < 0.24)
if opt('--mask', 'dark') == 'ref':   # any hair colour (white, auburn, sandy): reference = median texel of the crown (top 2.5 cm)
  crw = head & (C[:, 2] > top - 0.025) & ~((sat > 0.45) & (lum > 0.25)); ref = np.median(fc[crw], 0); rl = ref @ np.array([0.2126, 0.7152, 0.0722]); rs = (ref.max() - ref.min()) / max(ref.max(), 1e-6)
  hairf = head & (np.abs(np.log((lum + 0.03) / (rl + 0.03))) < float(opt('--ref-lum', '0.8'))) & (np.abs(sat - rs) < float(opt('--ref-sat', '0.16'))) & ~in_face(C)
  rep['ref_rgb'] = ref.round(3).tolist()
  # tribe 20 Dec: light/neutral hides and shirts pass the ref colour test -> below the chin keep only faces near the head axis
  # (not shoulders), then only pieces connected to the crown (welded by position: scans are UV-split)
  hairf &= ~((C[:, 2] < fz[0] - 0.03) & (np.linalg.norm(C[:, :2] - ax, axis=1) > float(opt('--neck-r', '0.12'))))
  from scipy.sparse import coo_matrix
  from scipy.sparse.csgraph import connected_components
  _fi = np.nonzero(hairf)[0]; _, _wid = np.unique(np.round(V / 0.0005).astype(np.int64), axis=0, return_inverse=True); _tv = _wid.ravel()[T[_fi]]
  _A = coo_matrix((np.ones(_tv.size), (np.repeat(np.arange(len(_fi)), 3), _tv.ravel())), shape=(len(_fi), int(_wid.max()) + 1)).tocsr()
  _nc, _lb = connected_components(_A @ _A.T, directed=False); _crown = np.unique(_lb[C[_fi, 2] > top - 0.06])
  _keep = np.isin(_lb, _crown); rep['ref_off_crown_faces'] = int((~_keep).sum()); hairf[_fi[~_keep]] = False
else:
  hairf = head & (lum < float(opt('--luma', '0.25'))) & (sat < float(opt('--sat', '0.22'))) & ~in_face(C)
# the matte under-volume also covers dark neutral faces inside the face cone (sideburn / jaw-side locks): left with the
# scan's own material they rendered as glossy black shards beside the jaw. Skin never passes sat < 0.18 (skin ~0.44).
if opt('--hair-grow', ''):   # scan elder 21 Dec: grey hair texels painted on skin faces at the temple (missed by the ref test) showed as a flat grey square: they grow hair too
  from scipy.spatial import cKDTree as _KD
  _gd, _ = _KD(C[hairf]).query(C, distance_upper_bound=float(opt('--hair-grow', '0.015'))); _hg = head & ~hairf & np.isfinite(_gd) & (sat < 0.13) & (lum > 0.2) & ~in_face(C, 0.75)
  hairf |= _hg; rep['hair_grown_faces'] = int(_hg.sum())
shellf = hairf | (head & (lum < 0.2) & (sat < float(opt('--shell-sat', '0.18'))))
# grow the shell set: scan-shell shards beside the jaw and under the band had specular highlights in their texels
# (lum 0.2-0.35) and stayed glossy black. Any head face within 12 mm of the shell set that is darkish and not skin-hued joins.
from scipy.spatial import cKDTree
_kd = cKDTree(C[shellf]); _dd, _ = _kd.query(C, distance_upper_bound=float(opt('--shell-grow', '0.012')))
_skin_hue = (sat > 0.3) & (fc[:, 0] > fc[:, 1]) & (fc[:, 1] > fc[:, 2])
_eyes = in_face(C, 0.55) & (C[:, 2] > fz[0] + 0.05)   # eyes/brows are dark and neutral too: never shell (r g3 = black mask slashes)
shellf |= head & np.isfinite(_dd) & (lum < 0.4) & ~_skin_hue & (sat < 0.35) & ~_eyes
if opt('--scalp', ''):   # short hair (scan elder 21 Dec): bare-scalp/blown-out patches in the crown and back read as pink holes -> all shell
  _sz, _sb = [float(x) for x in opt('--scalp', '').split(',')]; _hh = C[:, :2] - ax; _cc = (_hh @ fr) / np.maximum(np.linalg.norm(_hh, axis=1), 1e-6)
  _sc = head & ~in_face(C) & ~((_cc > 0.45) & ~hairf) & (((C[:, 2] > top - _sz)) | ((_cc < float(opt('--scalp-back', '-0.3'))) & (C[:, 2] > top - _sb))); shellf |= _sc; rep['scalp_faces'] = int(_sc.sum())
  if opt('--nape', ''):   # elder 21 Dec: dark dirty nape texels under the hair edge -> clipped-hair grey shell down to the collar (no roots: clean short-back edge)
    _nz, _nc = [float(x) for x in opt('--nape', '').split(',')]; _np = head & (_cc < _nc) & (C[:, 2] > top - _nz) & ~_sc; shellf |= _np; rep['nape_faces'] = int(_np.sum())
  if opt('--scalp-roots', '0') == '1': hairf |= _sc   # elder nape: dark scan hair below the grey mask grows hair too
bandf = head & (C[:, 2] > top - 0.12) & (sat > 0.35) & (lum > 0.2); rep['band_faces'] = int(bandf.sum())
P0, P1, P2 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; fn = np.cross(P1 - P0, P2 - P0); area = np.linalg.norm(fn, axis=1) / 2; fn = fn / np.maximum(2 * area[:, None], 1e-12)
hc = np.r_[ax, top - 0.12]; fn = np.where(((C - hc) * fn).sum(1)[:, None] < 0, -fn, fn)
# face thread rule (20 Dec, --lm MediaPipe 478 landmarks raycast on the rest figure): shell faces inside the face oval and
# in the throat (under the jaw, in front of the neck) are skin, never shell: pulled in + darkened they showed as black
# shards on her throat under the strands. Rest figure faces -y.
LMF = opt('--lm', ''); TMF = np.zeros(len(C), bool); lockf = np.zeros(len(C), bool); tuft = np.zeros(len(C), bool)
if LMF:
  from matplotlib.path import Path as MP
  L3 = np.array([q if q is not None else [np.nan] * 3 for q in json.load(open(LMF))], float)
  OV = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
  ov = L3[OV][:, [0, 2]]; ov = ov[~np.isnan(ov).any(1)]; chin = L3[152]
  oval = MP(ov).contains_points(C[:, [0, 2]]) & (C[:, 1] < chin[1] + 0.06) & (C[:, 2] > chin[2] + 0.005)
  throat = (C[:, 2] < chin[2] + 0.02) & (C[:, 1] < chin[1] + 0.09) & (np.abs(C[:, 0] - chin[0]) < float(opt('--throat-w', '0.065')))   # 0.11 also took the jaw-side locks: raw grey lumps beside the neck
  rep['lm_oval_faces'] = int((shellf & oval).sum()); rep['lm_throat_faces'] = int((shellf & throat).sum())
  shellf &= ~(oval | throat); hairf &= ~(oval | throat)
  # neck locks (launch lead 20 Dec: dark GLOSSY lump beside her left neck): hair-coloured scan faces beside the throat kept the
  # scan skin material. They become 'hair_lock': scan texture x0.6, matte, no pull (pulled/darker = the old black shards).
  # front-of-throat locks (owner 20 Dec: hair growing from the chin): cut away, the rig's backing neck shows there
  tuft = tuft | ((C[:, 2] < chin[2] + float(opt('--cut-z', '0.03'))) & (np.abs(C[:, 0] - chin[0]) < float(opt('--cut-w', '0'))) & (C[:, 1] < chin[1] + float(opt('--cut-y', '0.09'))) & (lum < 0.2) & (sat < 0.25) & ~oval)   # OFF by default: cutting exposed a ragged grey/tan backing (20 Dec); --cut-w 0.11 to try
  rep['throat_lock_faces_cut'] = int(tuft.sum())
  lockf = (C[:, 2] < chin[2] + 0.03) & (np.abs(C[:, 0] - chin[0]) > 0.025) & (np.abs(C[:, 0] - chin[0]) < 0.12) & (C[:, 1] < chin[1] + 0.12) & (lum < 0.16) & (sat < 0.22) & ~oval
  rep['lm_lock_faces'] = int(lockf.sum())
  # front hairline (face thread rule, 20 Dec): shell under the headband/temples darkened + pulled = jagged black triangles
  # in 3/4 and profile; left as the scan's own short scalp hair it reads clean. Roots stay (strands still grow there).
  fh = L3[10]; brow_z = float(np.nanmax(L3[[105, 334, 66, 296], 2]))
  hl = (C[:, 2] > brow_z + 0.01) & (C[:, 1] < fh[1] + float(opt('--hl-depth', '0.11'))) & (np.abs(C[:, 0] - fh[0]) < float(opt('--hl-half', '0.10')))
  rep['lm_hairline_faces'] = int((shellf & hl).sum()); shellf &= ~hl
  if opt('--temple-matte', '0') == '1':   # round 12: grey-blue mottled scalp between band and curls at the temples -> flat matte lock material (no pull)
    _tm = hl & head & ~oval & (np.abs(C[:, 0] - fh[0]) > 0.045)
    lockf |= _tm; TMF = _tm; rep['temple_matte_faces'] = int(_tm.sum())
  _ear_y = float(np.nanmax(L3[[234, 454], 1])); _fl = head & ~oval & ~throat & ~hl & (C[:, 1] > _ear_y + 0.01) & (C[:, 2] > chin[2]) & (lum > float(opt('--fleck-lum', '0.3')))
  shellf |= _fl; rep['hair_flecks_shelled'] = int(_fl.sum())   # round 6: white specks glinting inside the hair behind the ear
if opt('--jaw-roots', '1') == '1':   # jaw-side locks (dark neutral faces in the face cone): roots there too, strands entering the face box are dropped anyway
  hairf = hairf | (shellf & ~in_face(C, FCJ))
BAND = opt('--band', '')   # era I (people thread 20 Dec): the printed scarf headband is modern -> plain hide or plant-fibre band
bandv = np.zeros(len(C), bool); bandcut = np.zeros(len(C), bool)
if BAND and bandf.any():   # computed before growth so ringlets rooted on/against the band are dropped too
  if LMF:   # landmark rule (20 Dec): above the brows, outside the face oval, not hair-like; print = bright, blue, or vivid
    _sk = (fc[:, 0] >= fc[:, 1]) & (fc[:, 1] >= fc[:, 2]) & (sat > 0.2) & (sat < 0.62) & (lum < 0.4) & (C[:, 2] < brow_z + float(opt('--skin-zone', '0.045')))   # forehead skin; higher up orange = print (reviewer 18:45: orange specks across the band)
    bandv = head & ~oval & (C[:, 2] > brow_z + 0.012) & ~((lum < 0.16) & (sat < 0.22)) & ~_sk & ((lum > 0.2) | (fc[:, 2] > fc[:, 0]) | (sat > 0.6))
    bandv &= ~((C[:, 1] < fh[1] + 0.05) & (C[:, 2] < fh[2] + 0.004))   # forehead highlights below the hairline landmark
    _kb = cKDTree(C[bandv]); _db, _ = _kb.query(C, distance_upper_bound=0.006)   # close pin-holes in the print
    bandv |= head & ~oval & (C[:, 2] > brow_z + 0.012) & np.isfinite(_db) & ~((lum < 0.12) & (sat < 0.22)) & ~_sk & ~((C[:, 1] < fh[1] + 0.05) & (C[:, 2] < fh[2] + 0.004))
    # keep only big connected pieces of the band (stray forehead/temple highlights are small islands, 20 Dec); scan is UV-split: weld by position
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _fi = np.nonzero(bandv)[0]; _, _wid = np.unique(np.round(V / 0.0005).astype(np.int64), axis=0, return_inverse=True); _tv = _wid.ravel()[T[_fi]]; _nv = int(_wid.max()) + 1; _r = np.repeat(np.arange(len(_fi)), 3)
    _A = coo_matrix((np.ones(len(_r)), (_r, _tv.ravel() if _tv.ndim == 2 else _tv)), shape=(len(_fi), _nv)).tocsr(); _ff = (_A @ _A.T)
    _nc, _lb = connected_components(_ff, directed=False); _sz = np.bincount(_lb)
    bandv[_fi[_sz[_lb] < 0.08 * len(_fi)]] = False; rep['band_islands_dropped'] = int((_sz < 0.08 * len(_fi)).sum())
    _ob, _ = cKDTree(C[bandv]).query(C, distance_upper_bound=float(opt('--speck-r', '0.015')))   # orange / white print specks along the edge and by the ears
    _blo = np.percentile(C[bandv, 2], 3) if bandv.any() else brow_z; bandv |= head & ~oval & np.isfinite(_ob) & (C[:, 2] > _blo) & ((_ob < 0.015) | (C[:, 1] > fh[1] + 0.06)) & (((sat > 0.42) & (lum > 0.1)) | ((lum > 0.3) & (sat < 0.25)) | ((sat > 0.28) & (fc[:, 1] > fc[:, 0]))) & ~_sk
    # opening (erode then dilate), OFF by default: cut shards fell back to shell = darkened print showing (20 Dec)
    _OP = float(opt('--band-open', '0')); _nb = head & ~bandv
    _de, _ = cKDTree(C[_nb]).query(C[bandv], distance_upper_bound=max(_OP, 1e-4)); _core = np.nonzero(bandv)[0][~np.isfinite(_de)]
    if _OP > 0 and len(_core):
      _do, _ = cKDTree(C[_core]).query(C, distance_upper_bound=_OP * 1.15); bandcut = bandv & ~np.isfinite(_do); bandv &= ~bandcut
      rep['band_shards_cut'] = int(bandcut.sum())
    _htop = np.percentile(C[hairf, 2], 99.5) if hairf.any() else top
    _tf = bandv & (C[:, 2] > _htop + 0.004); _tf |= head & ~bandv & (C[:, 2] > _htop + float(opt('--crown-cut', '0.006'))); tuft |= _tf;   # + spiky knot remnant on the crown (reviewer 18:45) rep['band_tuft_faces'] = int(_tf.sum())   # scarf knot tails sticking up: removed
  else:
    bandv = bandf | (head & (C[:, 2] > top - 0.12) & (sat > 0.25) & (lum > 0.12) & ~_skin_hue & ~in_face(C, FC))   # navy/white print parts too
idx = np.nonzero(hairf)[0]; rep['hair_faces'] = int(len(idx)); rep['hair_area_m2'] = round(float(area[idx].sum()), 4)
NR = int(opt('--rings', '0')) or (int(float(opt('--rings-per-m2', '0')) * area[idx].sum()) if '--rings-per-m2' in A or STY else 2200); rep['rings'] = NR; pick = rng.choice(idx, NR, p=area[idx] / area[idx].sum())
a, b = rng.random(NR), rng.random(NR); fl = a + b > 1; a[fl], b[fl] = 1 - a[fl], 1 - b[fl]
R = P0[pick] + a[:, None] * (P1[pick] - P0[pick]) + b[:, None] * (P2[pick] - P0[pick]); n = fn[pick]
dep = rng.uniform(float(opt('--dmin', '-0.018')), float(opt('--dmax', '0.002')), NR); R = R + n * dep[:, None]   # layers under the shell
g = np.array([0, 0, -1.0]); tg = g - (n @ g)[:, None] * n; tl = np.linalg.norm(tg, axis=1, keepdims=True)
rad = np.c_[R[:, :2] - ax, np.zeros(NR)]; rad /= np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-6)
tg = np.where(tl > 0.3, tg / np.maximum(tl, 1e-6), rad - (rad * n).sum(1, keepdims=True) * n)   # crown: fall away from the parting
d = tg + n * float(opt('--out', '0.25')) + rng.normal(0, 0.15, (NR, 3))
if opt('--comb', ''):   # combed-back short hair (scan elder 21 Dec): bias growth toward the back, kept on the scalp tangent
  _cb = np.array([float(x) for x in opt('--comb', '').split(',')]); _cb = _cb - (n @ _cb)[:, None] * n; d = d + _cb
col = np.clip(fc[pick] ** 2.2 * 0.45, 0, 1)
crown = (R[:, 2] - (top - 0.15)) / 0.15; Lm = float(opt('--len', '0.085'))
L = Lm * rng.uniform(0.65, 1.3, NR) * np.clip(1 - 0.35 * crown, 0.6, 1.1)   # crown ringlets shorter, they sit on top
# ringlets end where the scanned hair ends: a ringlet hangs at most to the shell's local lower edge (+1.5 cm), so it
# never trails onto the shirt (r2 had 8 cm coils lying on her chest and neck)
Hz = C[idx]; ang = np.arctan2(Hz[:, 1] - ax[1], Hz[:, 0] - ax[0]); bins = np.linspace(-np.pi, np.pi, 25)
lo = np.array([np.percentile(Hz[(ang >= bins[i]) & (ang < bins[i + 1]), 2], 3) if ((ang >= bins[i]) & (ang < bins[i + 1])).sum() > 20 else top - 0.3 for i in range(24)])
ra = np.clip(np.digitize(np.arctan2(R[:, 1] - ax[1], R[:, 0] - ax[0]), bins) - 1, 0, 23)
L = np.minimum(L, np.maximum(R[:, 2] - lo[ra] + 0.015, 0.02) * 1.15); rep['len_mm_p50'] = round(float(np.median(L)) * 1000, 1)
shell = BVHTree.FromPolygons([Vector(p) for p in V], T[hairf | skin | bandf].tolist())
def collide(p_):   # flat styles: keep the ringlet on/over the baked hair shell
  q, nn, i, dd = shell.find_nearest(Vector(p_))
  return (np.array(q[:]), np.array(nn[:])) if q is not None and dd < 0.03 else (None, None)
FLAT = opt('--flat', '0') == '1'   # tied back / pinned / braids lying on the head: stiff, hugging the shell
st, Hc = ringlets(R, d, n, L, col, {'seed': int(opt('--seed', '5')), 'K': int(opt('--K', '56')), 'per': int(opt('--per', '36')), 'stiff': 0.45 if FLAT else 0.55, 'braid': int(float(opt('--braid', '0'))),
     'collide': None,
     'gravity': float(opt('--grav', '0.35')), 'coil_r': float(opt('--coil', '0.0045')), 'coil_period': float(opt('--period', '0.013')),
     'spread': float(opt('--spread', '0.0018')), 'stray': float(opt('--stray', '0.04')), 'root_r': float(opt('--r', '5e-5')), 'tip_tone': 1.3})
# drop strands that cross the face or run into the headband
Pm = st.P; bad = in_face(Pm[:, 3:], FCD).any(1)
if bandf.any():
  bb = BVHTree.FromPolygons([Vector(p) for p in V], T[bandf | bandv].tolist()); lab = np.repeat(np.arange(len(Hc)), int(opt('--per', '36')))
  hitr = np.array([any((lambda r: r[0] is not None and r[3] < float(opt('--band-clear', '0.006')))(bb.find_nearest(Vector(q))) for q in Hc[i, 4::4]) for i in range(len(Hc))])
  bad |= hitr[lab]; rep['band_rings_dropped'] = int(hitr.sum())
ring_cut = np.zeros(len(Hc), bool)
if LMF:   # owner 20 Dec (GPU turntable): strands grew from the chin / across the throat. Nothing may enter the box in front of
  # the throat under the jaw: whole ringlets that enter it are dropped (cards too), and any stray strand point there.
  def _thr(X): return (X[..., 2] < chin[2] + float(opt('--thr-z', '0.012'))) & (np.abs(X[..., 0] - chin[0]) < float(opt('--thr-w', '0.075'))) & (X[..., 1] < chin[1] + float(opt('--thr-y', '0.065')))
  _ey = float(np.nanmax(L3[[234, 454], 1])); _jaw = lambda X: (X[..., 2] < chin[2] + float(opt('--jaw-z', '0'))) & (X[..., 1] < _ey + float(opt('--jaw-y', '0')))
  ring_cut = _thr(Hc).any(1) | (_jaw(Hc).any(1) if '--jaw-z' in A else False); bad |= ring_cut[lab] | _thr(Pm).any(1); rep['throat_rings_dropped'] = int(ring_cut.sum())
rep['face_strands_dropped'] = int(in_face(Pm[:, 3:], FCD).any(1).sum()); keep = ~bad
st = Strands(st.P[keep], st.colour[keep], st.tip[keep], st.radius[keep]); rep['strands'] = len(st)
ob = to_curves(st, 'coil_fibres', hair_material('coil_mat', melanin=float(opt('--mel', '0.96')), redness=float(opt('--red', '0.15')), rough=float(opt('--rough', '0.28')), grey=float(opt('--grey', '0'))))
ring_keep = (keep.reshape(len(Hc), -1).mean(1) > 0.5) & ~ring_cut   # cards only where the strands survived the face/band drops
ob.data.materials[0].node_tree.nodes['Principled Hair BSDF'].inputs['Random Color'].default_value = float(opt('--rand', '0.08'))
np.save(OUT.replace('.blend', '_rings.npy'), Hc[ring_keep].astype(np.float32)); rep['rings_kept'] = int(ring_keep.sum())   # centrelines for game cards / springs
# under-volume: hair faces pulled in and darkened (no pull near the face so the hairline does not open)
if opt('--shell-bare', ''):   # scan elder 21 Dec: skin-hued shell faces with no hair rooted near them showed as flat grey patches on bare temples
  _rd, _ = cKDTree(Hc[ring_keep][:, 0]).query(C, distance_upper_bound=float(opt('--shell-bare', '0.01')))
  _bare = shellf & ~np.isfinite(_rd) & (fc[:, 0] >= fc[:, 1]) & (fc[:, 1] >= fc[:, 2]) & (sat > 0.12); shellf &= ~_bare; rep['shell_bare_faces'] = int(_bare.sum())
SIN = float(opt('--shell-in', '0.012')); hv = np.unique(T[shellf])
# normals on WELDED positions: the scan is UV-split, per-copy normals pulled seam copies apart = the shell tore into ~6k floating shards (round 5)
_kw = np.unique(np.round(V / 0.0005).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); vn = np.zeros((_kw.max() + 1, 3)); np.add.at(vn, _kw[T[shellf]].ravel(), np.repeat(fn[shellf], 3, 0)); vn = vn[_kw]
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9); h = V[hv, :2] - ax; cfa = (h @ fr) / np.maximum(np.linalg.norm(h, axis=1), 1e-6)
pull = np.clip((FC - cfa) / 0.25, 0, 1)
if bandf.any():   # no pull next to the band: pulled shell there left dark spikes poking over the band edge (launch lead 20 Dec)
  _bd, _ = cKDTree(C[bandf | bandv]).query(V[hv], distance_upper_bound=0.02); pull = pull * np.clip(np.nan_to_num(_bd, posinf=0.02) / 0.02, 0, 1)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
dW = -(vn[hv] * SIN * pull[:, None])
NSM = int(opt('--shell-smooth', '0'))   # face thread round 5: the scan shell's spiky triangles poked past the cards as shards: smooth it to a soft volume
if NSM > 0:
  _k = np.unique(np.round(V / 0.0005).astype(np.int64), axis=0, return_inverse=True)[1].ravel()   # weld by position (UV-split scan)
  _U = np.zeros((_k.max() + 1, 3)); np.add.at(_U, _k, V); _U /= np.maximum(np.bincount(_k, minlength=len(_U)), 1)[:, None]
  _Ts = _k[T[shellf]]; _E = np.r_[_Ts[:, [0, 1]], _Ts[:, [1, 2]], _Ts[:, [2, 0]]]; _E = np.r_[_E, _E[:, ::-1]]
  _fix = np.zeros(len(_U), bool); _fix[_k[T[~shellf]].ravel()] = True   # rim shared with skin/band stays put
  _mv = np.zeros(len(_U), bool); _mv[_Ts.ravel()] = True; _mv &= ~_fix; _deg = np.maximum(np.bincount(_E[:, 0], minlength=len(_U)), 1)[:, None]
  _W = _U.copy()
  for _ in range(NSM):
    _nb = np.zeros_like(_W); np.add.at(_nb, _E[:, 0], _W[_E[:, 1]]); _W[_mv] = 0.5 * _W[_mv] + 0.5 * (_nb / _deg)[_mv]
  dW = dW + (_W - _U)[_k[hv]] * pull[:, None]   # round 6: smoothing by the band/face moved hairline faces into a floating flap; rep['shell_smooth'] = NSM
co[hv] += dW @ np.linalg.inv(M[:3, :3]).T; me.vertices.foreach_set('co', co.ravel()); me.update()
if NSM > 0 and me.has_custom_normals:   # the scan's stored normals still described the old spiky shell = faceted shards in shading: re-derive them on the shell (welded, smooth)
  _cn = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', _cn) if hasattr(me, 'corner_normals') else None; _cn = _cn.reshape(-1, 3)
  _co = co.reshape(-1, 3); _tl = np.array([p_.vertices[:3] for p_ in me.polygons]); _fn = np.cross(_co[_tl[:, 1]] - _co[_tl[:, 0]], _co[_tl[:, 2]] - _co[_tl[:, 0]])
  _kl = np.unique(np.round(_co / 0.0005).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); _vn = np.zeros((_kl.max() + 1, 3))
  me.calc_loop_triangles(); _sh = np.zeros(len(me.polygons), bool); _sh[np.array([t.polygon_index for t in me.loop_triangles])[shellf]] = True
  _fw = (_co[_tl[:, 0]] @ M[:3, :3].T + M[:3, 3]) - hc; _fn = np.where(((_fn @ M[:3, :3].T) * _fw).sum(1)[:, None] < 0, -_fn, _fn)   # outward like fn
  for c_ in range(3): np.add.at(_vn, _kl[_tl[_sh, c_]], _fn[_sh])
  _vn /= np.maximum(np.linalg.norm(_vn, axis=1, keepdims=True), 1e-12)
  _lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', _lv); _lp = np.repeat(np.arange(len(me.polygons)), [p_.loop_total for p_ in me.polygons])
  _m = _sh[_lp]; _cn[_m] = _vn[_kl[_lv[_m]]]; me.normals_split_custom_set([tuple(x) for x in _cn]); me.update(); rep['shell_normals'] = int(_m.sum())
src = me.materials[0]; sh = src.copy(); sh.name = 'hair_shell'; me.materials.append(sh); si = len(me.materials) - 1
bs = next(x for x in sh.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); tx = next(x for x in sh.node_tree.nodes if x.type == 'TEX_IMAGE')
mul = sh.node_tree.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
_st = 0.3 if (float(opt('--mel', '0.96')) > 0.8 and float(opt('--grey', '0')) < 0.3) else 0.6   # light/grey hair: a 0.3 shell read as a dark cap under pale cards (tribe elder 20 Dec)
mul.inputs[7].default_value = (_st, _st * 0.95, _st * 0.92, 1); rep['shell_tone'] = _st; sh.node_tree.links.new(tx.outputs['Color'], mul.inputs[6]); sh.node_tree.links.new(mul.outputs[2], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.95; bs.inputs['Specular IOR Level'].default_value = 0.05
if opt('--shell-flat', '') :   # constant shell colour: scan texels under the hair carried shirt purple / print flecks (reviewer 18:45)
  _fl = [float(x) for x in opt('--shell-flat', '').split(',')]
  for l_ in list(sh.node_tree.links):
    if l_.to_socket == bs.inputs['Base Color']: sh.node_tree.links.remove(l_)
  bs.inputs['Base Color'].default_value = (*_fl, 1)
mi = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', mi); fpoly = np.array([t.polygon_index for t in me.loop_triangles])
mi[fpoly[shellf & ~in_face(C, FC)]] = si;   # inside the face cone (hairline, jaw locks) keep the scan's own texture: darkened there it read as jagged black blocks on the forehead
lockf |= shellf & in_face(C, FC) & (C[:, 2] < fz[0] + 0.03)   # jaw-side locks in the face cone: same matte lock look
if lockf.any():
  lk = sh.copy(); lk.name = 'hair_lock'; me.materials.append(lk); li_ = len(me.materials) - 1
  next(x for x in lk.node_tree.nodes if x.type == 'MIX' and x.blend_type == 'MULTIPLY').inputs[7].default_value = (0.6, 0.58, 0.56, 1)
  mi[fpoly[lockf]] = li_
rep['shell_faces'] = int(shellf.sum()); me.polygons.foreach_set('material_index', mi); me.update()
if BAND and bandf.any():
  bm_ = bpy.data.materials.new('era_band'); bm_.use_nodes = True; nt_ = bm_.node_tree; bb_ = nt_.nodes['Principled BSDF']
  # plain dyed hide, flat colour (the scan's own shading carried the print through, 20 Dec)
  _hc = {'hide': (0.075, 0.045, 0.026, 1), 'fibre': (0.16, 0.12, 0.07, 1)}[BAND]
  bb_.inputs['Base Color'].default_value = _hc   # constant: glTF export drops procedural nodes
  bb_.inputs['Roughness'].default_value = 0.95; bb_.inputs['Specular IOR Level'].default_value = 0.0   # matte: 0.85/0.2 read as a glossy flat sheet
  me.materials.append(bm_); bi_ = len(me.materials) - 1; mi[fpoly[bandv]] = bi_; mi[fpoly[bandcut]] = si; me.polygons.foreach_set('material_index', mi); me.update(); rep['band_' + BAND] = int(bandv.sum())
if LMF and opt('--island-cut', '1') == '1':   # thin dark slivers floating on the tunic back (reviewer 20:31): small shell islands below the chin
  from scipy.sparse import coo_matrix
  from scipy.sparse.csgraph import connected_components
  _fi = np.nonzero(shellf | lockf)[0]
  if len(_fi):
    _, _wid = np.unique(np.round(V / 0.0005).astype(np.int64), axis=0, return_inverse=True); _tv = _wid.ravel()[T[_fi]]
    _A = coo_matrix((np.ones(_tv.size), (np.repeat(np.arange(len(_fi)), 3), _tv.ravel())), shape=(len(_fi), int(_wid.max()) + 1)).tocsr()
    _nc, _lb = connected_components(_A @ _A.T, directed=False); _sz = np.bincount(_lb)
    _isl = (_sz[_lb] < int(opt('--island-faces', '40'))) & ((C[_fi, 2] < chin[2]) | (opt('--island-all', '0') == '1'));   # round 8: dark specks beside the hair against the sky
    tuft[_fi[_isl]] = True; rep['shell_islands_cut'] = int(_isl.sum())
SCOL = opt('--collide', '')   # round 7: shell/lock faces on the shoulders poked through the tunic once the arms are down (posecoat.py npz)
if SCOL and LMF:
  _z = np.load(SCOL); _CP = np.r_[_z['P0'], _z['P1']]; _CN = np.r_[_z['N0'], _z['N1']]; _fi = np.nonzero((shellf | lockf) & (C[:, 2] < chin[2]))[0]
  if len(_fi):
    _d, _ix = cKDTree(_CP).query(C[_fi], k=6); _sd = ((C[_fi] - _CP[_ix].mean(1)) * _CN[_ix].mean(1)).sum(1)
    _hit = (_d[:, 0] < 0.05) & (_sd < float(opt('--collide-gap', '0.012'))); tuft[_fi[_hit]] = True; rep['shell_collide_cut'] = int(_hit.sum())
if LMF and BAND and opt('--band-fill', ''):   # round 9: star-shaped scalp holes inside the band: faces mostly surrounded by band become band
  _r = float(opt('--band-fill', '0.008')); _bt = cKDTree(C[bandv]); _at = cKDTree(C[head & ~oval])
  _cand = np.nonzero(head & ~bandv & ~oval & ~tuft & (C[:, 2] > _blo))[0]
  _nb_b = np.array([len(x) for x in _bt.query_ball_point(C[_cand], _r)]); _nb_a = np.array([len(x) for x in _at.query_ball_point(C[_cand], _r)])
  _fill = _cand[(_nb_b > 0.6 * np.maximum(_nb_a, 1)) & (_nb_b >= 3)]
  bandv[_fill] = True; shellf[_fill] = False; lockf[_fill] = False; mi[fpoly[_fill]] = bi_; me.polygons.foreach_set('material_index', mi); me.update(); rep['band_fill_faces'] = int(len(_fill))
if LMF and opt('--shell-floor', ''):   # round 8: solid black shell sheet hanging below the cards onto shoulders/back; below this the cards alone carry the hair
  _sf = (shellf | lockf) & (C[:, 2] < chin[2] + float(opt('--shell-floor', '0'))); tuft |= _sf; rep['shell_floor_cut'] = int(_sf.sum())
if LMF and BAND and opt('--band-skin', ''):   # round 8: rainbow/white strips at the band edge are skin_scan faces: fold them into the band
  _bs = ~(shellf | lockf | bandv | oval | tuft) & head & (C[:, 2] > brow_z + 0.015) & ~((C[:, 1] < fh[1] + 0.06) & (C[:, 2] < _blo + 0.012))
  _bd2, _ = cKDTree(C[bandv]).query(C, distance_upper_bound=float(opt('--band-skin', '0.01'))); _bs &= np.isfinite(_bd2)
  _bd4, _ = cKDTree(C[bandv]).query(C, distance_upper_bound=float(opt('--temple-band', '0.025'))); _tb = TMF & np.isfinite(_bd4) & ~tuft; _bs |= _tb; lockf &= ~_tb   # temple faces next to the band: band, not black lock shards
  _bd3, _ = cKDTree(C[bandv]).query(C, distance_upper_bound=0.02); _bs |= hl & np.isfinite(_bd3) & ~bandv & ~tuft & (((sat > 0.3) & (lum > 0.08)) | (lum > 0.3))   # round 9: multicolour print speck at the temple (hairline faces keep scan texels)
  mi[fpoly[_bs]] = bi_; me.polygons.foreach_set('material_index', mi); me.update(); rep['band_skin_faces'] = int(_bs.sum())
if LMF and '--jaw-z' in A:   # round 7: dark lock clump under the jaw in front of the ear (chin_1/neck_7)
  _ey2 = float(np.nanmax(L3[[234, 454], 1])); _jf = (shellf | lockf) & (C[:, 2] < chin[2] + float(opt('--jaw-z', '0')) + 0.01) & (C[:, 1] < _ey2 + float(opt('--jaw-y', '0')))
  tuft |= _jf; rep['jaw_lock_faces_cut'] = int(_jf.sum())
if tuft.any():
  import bmesh
  _bm = bmesh.new(); _bm.from_mesh(me); _bm.faces.ensure_lookup_table(); _del = set(fpoly[tuft].tolist())
  bmesh.ops.delete(_bm, geom=[_bm.faces[i] for i in _del], context='FACES'); _bm.to_mesh(me); _bm.free(); me.update()
if BAND and opt('--band-grain', ''):   # round 12: flat painted band -> hide grain (tunic buckskin, darker) on cylindrical UVs of the band corners only
  _bi = [i for i, m_ in enumerate(me.materials) if m_ and m_.name == 'era_band']
  if _bi:
    _bi = _bi[0]; _pm = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', _pm)
    _cw = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', _cw); _cw = _cw.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    # majority filter on the band edge (sawtooth teeth): faces with >=2 band neighbours join, band faces with none leave
    _kv = np.unique(np.round(_cw / 0.0005).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    _pv = [tuple(_kv[list(p_.vertices)]) for p_ in me.polygons]; from collections import defaultdict; _ed = defaultdict(list)
    for fi_, vs_ in enumerate(_pv):
      for j_ in range(len(vs_)): _ed[tuple(sorted((vs_[j_], vs_[(j_ + 1) % len(vs_)])))].append(fi_)
    _nbr = defaultdict(set)
    for fs_ in _ed.values():
      for a_ in fs_:
        for b_ in fs_:
          if a_ != b_: _nbr[a_].add(b_)
    _isb = _pm == _bi; _skin0 = _pm == 0; _add = _rm = 0
    for _ in range(int(opt('--band-smooth', '2'))):
      _new = _isb.copy()
      for fi_ in np.nonzero(_isb | _skin0)[0]:
        nb_ = [b_ for b_ in _nbr[fi_]]; k_ = sum(_isb[b_] for b_ in nb_)
        if not _isb[fi_] and _skin0[fi_] and k_ >= 2: _new[fi_] = True; _add += 1
        elif _isb[fi_] and k_ == 0: _new[fi_] = False; _rm += 1
      _isb = _new
    _pm[_isb] = _bi; _pm[(~_isb) & (_pm == _bi)] = 0; me.polygons.foreach_set('material_index', _pm); me.update(); rep['band_smooth_add_rm'] = [_add, _rm]
    _tile = float(opt('--band-grain', '0.15')); ul_ = me.uv_layers.active; _uv = np.empty(len(me.loops) * 2); ul_.data.foreach_get('uv', _uv); _uv = _uv.reshape(-1, 2)
    _lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', _lv); _lp = np.repeat(np.arange(len(me.polygons)), [p_.loop_total for p_ in me.polygons])
    _m = _isb[_lp]; _P = _cw[_lv[_m]]; _ang = np.arctan2(_P[:, 1] - ax[1], _P[:, 0] - ax[0])
    _uv[_m] = np.c_[_ang * 0.09 / _tile, _P[:, 2] / _tile]; ul_.data.foreach_set('uv', _uv.ravel()); me.update()
    bm_ = me.materials[_bi]; nt_ = bm_.node_tree; bb_ = next(x for x in nt_.nodes if x.type == 'BSDF_PRINCIPLED'); GD = opt('--band-tex-dir', '/tmp/ah')
    _ti = nt_.nodes.new('ShaderNodeTexImage'); _ti.image = bpy.data.images.load(os.path.join(GD, 'buck_wear_smoked_buckskin_plain.png'))
    _mx = nt_.nodes.new('ShaderNodeMix'); _mx.data_type = 'RGBA'; _mx.blend_type = 'MULTIPLY'; _mx.inputs[0].default_value = 1.0; _mx.inputs[7].default_value = (*([float(opt('--band-tint', '0.42'))] * 3), 1)
    nt_.links.new(_ti.outputs['Color'], _mx.inputs[6]); nt_.links.new(_mx.outputs[2], bb_.inputs['Base Color'])
    _tn = nt_.nodes.new('ShaderNodeTexImage'); _tn.image = bpy.data.images.load(os.path.join(GD, 'buck_brown_leather_n.png')); _tn.image.colorspace_settings.name = 'Non-Color'
    _nm = nt_.nodes.new('ShaderNodeNormalMap'); _nm.inputs['Strength'].default_value = 0.7; nt_.links.new(_tn.outputs['Color'], _nm.inputs['Color']); nt_.links.new(_nm.outputs['Normal'], bb_.inputs['Normal'])
    bb_.inputs['Roughness'].default_value = 0.85; rep['band_grain_loops'] = int(_m.sum())
if opt('--head-skin', '0') == '1' and 'Head' in so.vertex_groups:   # face thread round 9: shell faces by the ears were skinned to shoulder/arm and swung onto the tunic with the arms down
  _hm = {i for i, m_ in enumerate(me.materials) if m_ and m_.name.startswith(('hair_shell', 'hair_lock', 'era_band'))}
  _vs = sorted({v for p_ in me.polygons if p_.material_index in _hm for v in p_.vertices}); _gH = so.vertex_groups['Head']
  for g_ in so.vertex_groups:
    if g_.name != 'Head': g_.remove(_vs)
  _gH.add(_vs, 1.0, 'REPLACE'); rep['head_skinned_verts'] = len(_vs)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
SHOT = opt('--shot', '')
if SHOT:
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt('--spp', '64')); sc.cycles.use_denoising = False
  sys.path.insert(0, os.path.join(HERE, '..', '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc); sc.render.resolution_x = int(opt('--w', '600')); sc.render.resolution_y = int(opt('--h', '700'))
  f = np.r_[ax, top - float(opt('--aimz', '0.16'))]; cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.62, 0.65, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
  base = np.degrees(np.arctan2(fr[1], fr[0]))
  for dl, e in ((40, 160), (-60, 70), (170, 90)):   # key, fill, rim relative to the face direction
    q = np.radians(base + dl); loc = (f[0] + 2 * np.cos(q), f[1] + 2 * np.sin(q), f[2] + 0.9)
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 1.2; l.location = loc; sc.collection.objects.link(l)
    l.rotation_euler = (Vector(f) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
  sc.view_settings.view_transform = 'AgX'
  for nm in opt('--views', 'front,q34,back').split(','):
    dl = {'front': 0, 'q34': 40, 'side': 90, 'back': 180, 'q34b': 135}.get(nm) if not nm.lstrip('-').isdigit() else float(nm); q = np.radians(base + dl); DI = float(opt('--dist', '0.95'))
    c = Vector((f[0] + DI * np.cos(q), f[1] + DI * np.sin(q), f[2])); cam.location = c; cam.rotation_euler = (Vector(f) - c).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (SHOT, nm); bpy.ops.render.render(write_still=True)
  WIND = int(opt('--wind', '0'))   # wind clip: ringlets sway as wholes (stiff near the root, free at the tip), gusts travel across the head
  if WIND:
    sc.render.resolution_x = int(opt('--ww', '540')); sc.render.resolution_y = int(opt('--wh', '630')); sc.cycles.samples = int(opt('--wspp', '96'))
    q = np.radians(base + float(opt('--wview', '30'))); DI = float(opt('--dist', '0.95')); c = Vector((f[0] + DI * np.cos(q), f[1] + DI * np.sin(q), f[2]))
    cam.location = c; cam.rotation_euler = (Vector(f) - c).to_track_quat('-Z', 'Y').to_euler()
    hcur = ob.data; P0w = st.P.copy(); Nn_, Kn = P0w.shape[:2]; tn = (np.arange(Kn) / (Kn - 1)) ** 1.6
    wd = np.r_[-fr * 0.3 + np.r_[-fr[1], fr[0]] * 0.95, 0.15]; wd /= np.linalg.norm(wd); ph = (P0w[:, 0] @ wd)[:, None] * 25.0
    amp = float(opt('--wamp', '0.02')); jit = rng.normal(0, 1, (Nn_, 1, 3)) * 0.15
    for fi in range(WIND):
      tt = fi / 24.0; gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.35 * tt - ph) + 0.25 * np.sin(2 * np.pi * 1.3 * tt - 1.7 * ph)
      D_ = amp * tn[None, :, None] * gust[..., None] * (wd[None, None] + jit) + amp * 0.25 * tn[None, :, None] * np.sin(2 * np.pi * 2.1 * tt - 3 * ph)[..., None] * np.array([0, 0, 1.0])
      hcur.position_data.foreach_set('vector', (P0w + D_).reshape(-1).astype(np.float32)); hcur.update_tag()
      sc.render.filepath = '%s_wind_%03d.png' % (SHOT, fi); bpy.ops.render.render(write_still=True)
print('COIL_FIBRES', OUT, json.dumps(rep))
