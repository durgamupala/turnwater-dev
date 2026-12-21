#!/usr/bin/env python3
"""Era I camp/chapter props gate (factory fix 21 Dec, review batch5: water_skin's neck folds were blown white and its body
a glossy pink-orange that read as roast meat; the dugout's interior baked to a flat black void; the clay pit read as a
near-black disc at night; the fish trap's battens read as rusted iron).
  python3 qa/era1_props_gate.py A.glb [B.glb ...] [--json out.json]        exit 1 if any glb FAILs
Over the texels each material's UVs actually use (glb_audit.uv_masks):
  white   base colour luminance > WHITE (0.82) on > 1 % : blown white patches (paper folds, unlit undersides). FAIL.
  black   base colour luminance < BLACK (0.018, linear) on > BLACK_SHARE (6 %) : bake void / black patch. Charred wood is
          dark grey-brown with ash highlights, not black. FAIL.
  leather skin/hide/leather/water_skin materials: mean roughness >= 0.6 (tanned hide is matte); mean albedo not pink/raw
          (sat (max-min)/max <= 0.62 and r/g <= 1.75: raw-flesh orange-pink fails). FAIL.
  rust    wood/withy/rod/bark/trap materials: no orange-saturated texels (sat > 0.72 and r/g > 1.9) on > 15 %: reads as
          rusted iron. FAIL.
  dark_pit clay_pit: the exposed clay (material name has 'clay') must be lighter than the earth around (mean lum ratio
          >= 1.25), so the dug pit reads at night. FAIL.
  stray   (from stone_gate) a small piece > 5 cm from everything else. FAIL.
Reads meshopt game files through qa/unpack.mjs (glb_audit.unpack_if_needed, GT_DIR=/tmp/gt).
"""
import sys, os, re, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_audit as GA
import stone_gate as SG

WHITE = float(os.environ.get('E1_WHITE', 0.82)); BLACK = float(os.environ.get('E1_BLACK', 0.018)); BLACK_SHARE = float(os.environ.get('E1_BLACK_SHARE', 0.06))
LEATHER = re.compile(r'skin|hide|leather', re.I); WOOD = re.compile(r'wood|withy|rod|bark|trap|willow|log', re.I)

def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def texels(J, B, mi, slot, masks, cache, sub=None):
  m = J['materials'][mi]; pbr = m.get('pbrMetallicRoughness', {})
  ref = pbr.get(slot) if sub is None else m.get(slot)
  im = GA.tex(J, B, ref, cache)
  if im is None: return None
  mk = masks.get(mi); g = im[..., :3]
  if mk is not None and mk.shape != g.shape[:2]:
    from PIL import Image as _I; mk = np.asarray(_I.fromarray(mk.astype(np.uint8) * 255).resize(g.shape[1::-1])) > 0
  return g[mk] if mk is not None and mk.any() else g.reshape(-1, g.shape[-1])

def check(path):
  src = GA.unpack_if_needed(path)
  if not src: return {'file': path, 'verdict': 'FAIL', 'issues': ['cannot decode (meshopt): set GT_DIR']}
  J, B = GA.load(src); iid, tw = SG.item_id(path, J); iss, warn = [], []
  masks = GA.uv_masks(J, B, 256); cache = {}; lums = {}
  for mi, m in enumerate(J.get('materials', [])):
    nm = (m.get('name') or '') + ' ' + iid
    c = texels(J, B, mi, 'baseColorTexture', masks, cache)
    if c is None: continue
    f = np.array(m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])[:3])
    cl = lin(np.clip(c, 0, 1)) * f[None]; L = cl @ np.array([0.2126, 0.7152, 0.0722]); lums[m.get('name') or str(mi)] = L.mean()
    ws, bs = float((L > WHITE).mean()), float((L < BLACK).mean())
    if ws > 0.01: iss.append('white: %s %.1f%% of texels blown white' % (nm, ws * 100))
    if bs > BLACK_SHARE: iss.append('black: %s %.1f%% of texels near black (bake void / black patch)' % (nm, bs * 100))
    mx, mn = cl.max(1), cl.min(1); sat = (mx - mn) / (mx + 1e-6); rg = cl[:, 0] / (cl[:, 1] + 1e-4)
    if LEATHER.search(nm):
      r = texels(J, B, mi, 'metallicRoughnessTexture', masks, cache)
      rm = float((r[:, 1] if r is not None else np.full(1, 1.0)).mean()) * float(m.get('pbrMetallicRoughness', {}).get('roughnessFactor', 1.0))
      mc = cl.mean(0); msat = (mc.max() - mc.min()) / (mc.max() + 1e-6); mrg = mc[0] / (mc[1] + 1e-6)
      if rm < 0.6: iss.append('leather: %s mean roughness %.2f: tanned hide is matte (>= 0.6)' % (nm, rm))
      if msat > 0.62 or mrg > 1.75: iss.append('leather: %s mean colour sat %.2f r/g %.2f: raw-flesh pink/orange, not tanned hide' % (nm, msat, mrg))
    if WOOD.search(nm):
      rs = float(((sat > 0.72) & (rg > 1.9)).mean())
      if rs > 0.15: iss.append('rust: %s %.0f%% orange-saturated texels: wood reads as rusted iron' % (nm, rs * 100))
  if re.search(r'clay_pit', iid):
    cl_ = [v for k, v in lums.items() if re.search('clay', k, re.I)]; ea = [v for k, v in lums.items() if not re.search('clay', k, re.I)]
    if cl_ and ea and max(cl_) < 1.25 * np.mean(ea): iss.append('dark_pit: exposed clay (lum %.3f) not lighter than the earth (%.3f): the pit reads as a dark disc' % (max(cl_), np.mean(ea)))
    if not cl_: warn.append('dark_pit: no clay-named material to compare')
  # stray pieces (stone_gate rule)
  ms = SG.meshes_world(J, B); pieces = []; total = 0
  for nm, V, T in ms:
    if re.search(r'_LOD[12]$', nm): continue
    c = SG.components(V, T); total += len(V)
    for k in np.unique(c): pieces.append((nm, V[c == k]))
  if len(pieces) > 1:
    sub = lambda P, n: P[np.linspace(0, len(P) - 1, min(n, len(P))).astype(int)]
    for i, (nm, s) in enumerate(pieces):
      if len(s) > 0.1 * total: continue
      rest = sub(np.concatenate([p for j, (_, p) in enumerate(pieces) if j != i]), 6000); q = sub(s, 400)
      d = min(np.linalg.norm(rest[k:k + 1500][None] - q[:, None], axis=2).min() for k in range(0, len(rest), 1500))
      if d > SG.STRAY_GAP: iss.append('stray: a piece of %s (%d verts) lies %.2f m from everything else' % (nm, len(s), d))
  return {'file': path, 'item': iid, 'verdict': 'FAIL' if iss else ('WARN' if warn else 'PASS'), 'issues': iss, 'warn': warn, 'lum': {k: round(float(v), 4) for k, v in lums.items()}}

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: k = a.index('--json'); js = a[k + 1]; a = a[:k] + a[k + 2:]
  R = [check(p) for p in a]
  for r in R: print('ERA1_PROPS_GATE', r['verdict'], r['file'], '; '.join(r['issues'] + r['warn']), r.get('lum', ''))
  if js: json.dump(R, open(js, 'w'), indent=1)
  sys.exit(1 if any(r['verdict'] == 'FAIL' for r in R) else 0)
