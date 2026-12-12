#!/usr/bin/env python3
"""CPU unit tests for qa/gloss_regions.py (numpy only, no Blender):  python3 qa/gloss_regions_test.py
A synthetic animal head (ellipsoid, snout tip at -Y) is laid out on a texture grid (rows = around the head, columns
= along it), so every texel has a 3D point, like the rasteriser gives the rig. Eyes, nose and mouth line are painted
dark on a brown coat; the source roughness has the broad low 'wet sheen' image-to-3D bakes into fur.
The whole-texture floor (the old delight.py behaviour) must fail these checks; the per-region floor must pass."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloss_regions as G

FAILS = []
def check(name, ok, detail=''):
  print(('PASS ' if ok else 'FAIL ') + name + ((' ' + detail) if detail else '')); ok or FAILS.append(name)

C = np.array([0.0, -0.8, 1.05]); RAD = np.array([0.11, 0.2, 0.11])   # head ellipsoid; snout tip at y = -1.0
FRAME = {'tip_y': -1.0, 'length': 0.36, 'xc': 0.0}
EYES = [np.array([0.0955, -0.76, 1.10]), np.array([-0.0955, -0.76, 1.10])]; NOSE = np.array([0.0, -0.995, 1.07])

def head_grid(n=160):
  # texel (i, j): i -> angle round the long axis, j -> position along it (a cylindrical UV unwrap)
  a = (np.arange(n) + 0.5) / n * 2 * np.pi; t = (np.arange(n) + 0.5) / n * np.pi
  A, T = np.meshgrid(a, t, indexing='ij')
  P = np.stack([RAD[0] * np.sin(T) * np.cos(A), -RAD[1] * np.cos(T), RAD[2] * np.sin(T) * np.sin(A)], -1) + C
  return P.astype(np.float32), np.ones((n, n), bool)

def paint(P, eyes=EYES, coat=(0.18, 0.09, 0.04), dark_face=False):
  rgb = np.empty(P.shape, np.float32); rgb[:] = coat
  rng = np.random.default_rng(1); rgb *= (0.85 + 0.3 * rng.random(P.shape[:2]))[..., None]   # fur variation
  if dark_face: rgb *= 0.35
  for e in eyes: rgb[np.linalg.norm(P - e, axis=-1) < 0.022] = (0.004, 0.003, 0.002)
  rgb[np.linalg.norm(P - NOSE, axis=-1) < 0.03] = (0.01, 0.009, 0.008)
  mouth = (P[..., 1] < -0.9) & (np.abs(P[..., 2] - 1.02) < 0.006); rgb[mouth] = (0.008, 0.006, 0.005)
  return rgb

def src_rough(P):
  r = np.full(P.shape[:2], 0.55, np.float32)
  r[(P[..., 0] > 0.05) & (P[..., 1] > -0.75)] = 0.2   # broad baked 'wet sheen' on the cheek: must still be floored
  for e in EYES: r[np.linalg.norm(P - e, axis=-1) < 0.022] = 0.15
  return r

def at(R, P, pt, r=0.008):
  m = np.linalg.norm(P - pt, axis=-1) < r
  return float(np.median(R[m]))

def old_floor(src, floor): return np.maximum(src, floor)   # delight.py before: one floor for the whole texture

P, cov = head_grid(); rgb = paint(P); src = src_rough(P); floor = G.CFG['kinds']['quad']['floor']
W, info = G.regions(P, rgb, cov, FRAME, 'quad')
eyes = [e for e in info.get('eyes', []) if not e['mirrored']]
check('both eyes found by their own blobs', len(eyes) == 2, str(info.get('eyes')))
for name, R in (('old whole-texture floor', old_floor(src, floor)), ('per-region floor', G.compose(src, floor, W, 'quad', cov))):
  print('--', name)
  ok_eye = all(at(R, P, e) <= 0.15 for e in EYES); ok_nose = at(R, P, NOSE + np.array([0, 0.01, 0.02])) <= 0.45
  ok_fur = at(R, P, np.array([0.11, -0.7, 1.05]), 0.02) >= floor - 1e-3   # cheek sheen floored
  ok_crown = at(R, P, np.array([0.0, -0.75, 1.16]), 0.02) >= floor - 1e-3
  ok_share = float((R < 0.3).mean()) <= 0.03
  res = [ok_eye, ok_nose, ok_fur, ok_crown, ok_share]
  if name.startswith('old'):
    check('old floor kills the eye and nose gloss (the bug)', not (ok_eye and ok_nose), 'eye %.2f nose %.2f' % (at(R, P, EYES[0]), at(R, P, NOSE + np.array([0, 0.01, 0.02]))))
  else:
    check('eyes keep a near-mirror cornea (<= 0.15)', ok_eye, '%.3f %.3f' % (at(R, P, EYES[0]), at(R, P, EYES[1])))
    check('wet nose stays glossy (<= 0.45)', ok_nose, '%.3f' % at(R, P, NOSE + np.array([0, 0.01, 0.02])))
    check('baked cheek sheen is still floored', ok_fur, '%.3f' % at(R, P, np.array([0.11, -0.7, 1.05]), 0.02))
    check('crown fur is still floored', ok_crown)
    check('glossy texels stay a small share (<= 3%)', ok_share, '%.4f' % float((R < 0.3).mean()))

# one eye hidden in the texture (painted over with coat): the other is mirrored, and only where the skin is dark
rgb1 = paint(P, eyes=EYES[:1]); W1, info1 = G.regions(P, rgb1, cov, FRAME, 'quad')
R1 = G.compose(src, floor, W1, 'quad', cov)
check('lone eye found, other side mirrored', any(e['mirrored'] for e in info1['eyes']) and len(info1['eyes']) == 2, str(info1['eyes']))
check('mirrored eye does not gloss coat (no dark skin there)', at(R1, P, EYES[1]) >= floor - 0.05, '%.3f' % at(R1, P, EYES[1]))
check('real eye still glossy', at(R1, P, EYES[0]) <= 0.15)

# a dark-faced animal (black bear): eyes still found, the wet regions capped so the face does not turn glossy
rgb2 = paint(P, dark_face=True); W2, info2 = G.regions(P, rgb2, cov, FRAME, 'quad'); R2 = G.compose(src, floor, W2, 'quad', cov)
wet = np.maximum(W2.get('nose', 0), W2.get('lips', 0)); share = float((wet > 0.5).mean())
check('dark face: wet regions within the cap', share <= G.CFG['kinds']['quad']['region_cap'] + 0.01, '%.3f' % share)
check('dark face: eyes still glossy', all(at(R2, P, e) <= 0.2 for e in EYES), '%.3f' % at(R2, P, EYES[0]))

# a pink nose on a grey-brown coat (rat): found by colour, not darkness
rgb3 = paint(P, coat=(0.11, 0.095, 0.08)); rgb3[np.linalg.norm(P - NOSE, axis=-1) < 0.03] = (0.6, 0.25, 0.25)
W3, _ = G.regions(P, rgb3, cov, FRAME, 'quad'); R3 = G.compose(src, floor, W3, 'quad', cov)
check('pink nose found by colour', at(R3, P, NOSE + np.array([0, 0.01, 0.02])) <= 0.45, '%.3f' % at(R3, P, NOSE + np.array([0, 0.01, 0.02])))

# a scalar-roughness material (no source texture): regions get their values, the rest the floor
R4 = G.compose(None, floor, W, 'quad', cov)
check('scalar source: eye glossy, coat floored', at(R4, P, EYES[0]) <= 0.1 and at(R4, P, np.array([0.0, -0.75, 1.16]), 0.02) >= floor - 1e-3)

# a source that is already glossier than the region value keeps its own gloss (a real scan's eye)
src5 = src.copy(); src5[np.linalg.norm(P - EYES[0], axis=-1) < 0.022] = 0.02
R5 = G.compose(src5, floor, W, 'quad', cov)
check('scan eye glossier than the target keeps its own value', at(R5, P, EYES[0]) <= 0.03, '%.3f' % at(R5, P, EYES[0]))

# rasteriser: a triangle covers the texels inside it, with interpolated attributes, in bpy pixel order (row 0 = v 0)
uv = np.array([[[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]], np.float32); attr = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]]], np.float32)
out, c = G.raster(uv, attr, 8, 8)
check('raster: lower-left triangle covered, upper-right not', c[0, 0] and not c[7, 7] and abs(out[0, 7, 0] - 7.5 / 8) < 1e-5 and abs(out[7, 0, 1] - 7.5 / 8) < 1e-5)
tiny = np.array([[[0.5, 0.5], [0.501, 0.5], [0.5, 0.501]]], np.float32); _, c2 = G.raster(tiny, attr, 8, 8)
check('raster: a sub-texel triangle still marks its texel', c2.sum() == 1)

print('GLOSS_REGIONS_TEST', 'PASS' if not FAILS else 'FAIL', FAILS)
sys.exit(1 if FAILS else 0)
