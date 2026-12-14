# Face region of the GNM skin tile in UV space (hockey_mask + ears), feathered. GNM UVs are semantic, so one mask
# serves every head: gnm_skin_mix.py lets donors vote ONLY inside it (13 Dec: donors' scalps - dark coils, grey crop,
# grey fill blocks - put a hairline patch on a bald parametric scalp). Data derived from GNM Head v3 (Apache-2.0).
#   python3 gnm_face_uvmask.py GNM.npz OUT.png [--size 1024]
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
A = sys.argv[1:]; S = int(A[A.index('--size') + 1]) if '--size' in A else 1024
Z = np.load(A[0], allow_pickle=True); nm = [str(n) for n in Z['vertex_group_names']]
G = Z['vertex_groups']; sel = (G[nm.index('hockey_mask')] > 0.5) | (G[nm.index('ears')] > 0.5)
TRI = Z['triangles'].astype(np.int64); TUV = Z['triangle_uvs'].astype(np.float64)
im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); n = 0
for t, uv in zip(TRI, TUV):
  if not sel[t].all() or (uv < 0).any() or (uv > 1).any(): continue
  d.polygon([(u * S, (1 - v) * S) for u, v in uv], fill=255); n += 1
ImageDraw.floodfill(im, (0, 0), 128)   # outside = 128; eye/nostril/mouth holes stay 0 -> fill them (lids and lips keep detail)
im = Image.fromarray(np.where(np.asarray(im) == 128, 0, 255).astype(np.uint8))
im = im.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(S / 256)); im.save(A[1])
# brows: dark on purpose, so gnm_skin_mix.py exempts them from its hair rule (14 Dec: women came out browless)
bsel = sum((G[nm.index(g)] > 0.5) for g in ('left_brow_region', 'middle_brow_region', 'right_brow_region')) > 0
bim = Image.new('L', (S, S), 0); bd = ImageDraw.Draw(bim)
for t, uv in zip(TRI, TUV):
  if bsel[t].sum() >= 2 and not ((uv < 0).any() or (uv > 1).any()): bd.polygon([(u * S, (1 - v) * S) for u, v in uv], fill=255)
bim.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(S / 512)).save(A[1].replace('face_uvmask', 'brow_uvmask'))
# lower face (lips, chin, cheeks, jaw): where the sexes differ (stubble, lip shape). Cross-sex donors (--cross in
# gnm_skin_mix.py) vote only OUTSIDE it - deep-skinned men had no deep-skinned male donor in HSRD (14 Dec)
lsel = sum((G[nm.index(g)] > 0.5) for g in ('upper_lip_region', 'lower_lip_region', 'chin_region', 'left_cheek_region', 'right_cheek_region', 'left_parotid_region', 'right_parotid_region')) > 0
lim = Image.new('L', (S, S), 0); ld = ImageDraw.Draw(lim)
for t, uv in zip(TRI, TUV):
  if lsel[t].sum() >= 2 and not ((uv < 0).any() or (uv > 1).any()): ld.polygon([(u * S, (1 - v) * S) for u, v in uv], fill=255)
lim.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(S / 160)).save(A[1].replace('face_uvmask', 'lower_uvmask'))
print('FACE_UVMASK', A[1], n, 'tris', round(float((np.asarray(im) > 127).mean()), 3))
