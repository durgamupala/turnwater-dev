# Even out Ama's neck skin in the scan texture (owner 20 Dec: "a mark on the neck"). Under the jaw the capture baked a
# deep shadow plus dark blotches where hair lay on the throat. Using the texel<->camera maps of a few neck views
# (face_texels.py), neck texels (between chin-NECK_LO and the jaw, not the face, not hair-material faces) get their
# low-frequency luminance lifted towards the jaw/cheek skin level (x NECK_TARGET), keeping their own pores/detail;
# texels much darker than their surroundings (blotches) are refilled from the local skin colour.
#   python neck_skin.py TEX_IN TEX_OUT LM_CHIN_NPZ HAIRMASK8K t_0.npz [t_1.npz ...]
#   env PALE 1.45 / PALE_SAT .55 (pale or grey texels vs local skin are refilled too),
#   env NECK_LO .13, NECK_TARGET .88, NECK_GAINMAX 1.7, BLOTCH .62, SIG 48 (px at 8K)
import sys, os, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
TI, TO, CH, HM = sys.argv[1:5]; TX = sys.argv[5:]; E = lambda k, d: float(os.environ.get(k, d))
chin = np.load(CH)['chin'] if CH.endswith('.npz') else np.array([float(x) for x in CH.split(',')])
tex = np.array(Image.open(TI).convert('RGB')).astype(np.float32) / 255; H, W = tex.shape[:2]
hair = np.array(Image.open(HM)) > 0
keys, P = {}, []
tu = np.concatenate([np.load(t)['tu'] for t in TX]); tv = np.concatenate([np.load(t)['tv'] for t in TX]); p = np.concatenate([np.load(t)['p'] for t in TX])
k = tv.astype(np.int64) * W + tu; _, first = np.unique(k, return_index=True); tu, tv, p = tu[first], tv[first], p[first]
ok = ~hair[tv, tu]; tu, tv, p = tu[ok], tv[ok], p[ok]; rel = p - chin
face = (rel[:, 1] < 0.035) & (rel[:, 2] > -0.005)
neck = (rel[:, 2] < 0.035) & (rel[:, 2] > -E('NECK_LO', '.13')) & ~face
ref = face & (rel[:, 2] > 0.01) & (rel[:, 2] < 0.07)
lum = lambda c: c @ np.array([0.2126, 0.7152, 0.0722], np.float32)
rl = np.median(lum(tex[tv[ref], tu[ref]])); print('ref lum', rl, 'neck lum', np.median(lum(tex[tv[neck], tu[neck]])))
M = np.zeros((H, W), np.float32); M[tv[neck], tu[neck]] = 1
L = lum(tex); s = E('SIG', '48')
num = cv2.GaussianBlur(L * M, (0, 0), s); den = cv2.GaussianBlur(M, (0, 0), s); LF = num / np.maximum(den, 1e-4)
C = cv2.GaussianBlur(tex * M[..., None], (0, 0), s) / np.maximum(den, 1e-4)[..., None]
target = E('NECK_TARGET', '.88') * rl
gain = np.clip(target / np.maximum(LF, 1e-3), 1.0, E('NECK_GAINMAX', '1.7'))
out = tex * gain[..., None]
sat = (tex.max(2) - tex.min(2)) / np.maximum(tex.max(2), 1e-3); SF = cv2.GaussianBlur(sat * M, (0, 0), s) / np.maximum(den, 1e-4)
pale = (L > E('PALE', '1.45') * LF) | (sat < E('PALE_SAT', '.55') * SF)  # capture holes filled grey/pale (unseen under the jaw)
bl = ((L < E('BLOTCH', '.62') * LF) | pale) & (M > 0)
blm = cv2.GaussianBlur(cv2.dilate(bl.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 3)
hp = L / np.maximum(cv2.GaussianBlur(L, (0, 0), 4), 1e-3)  # pore-scale detail, kept on refilled texels
fill = C * gain[..., None] * np.clip(hp, 0.85, 1.15)[..., None]
out = out * (1 - blm[..., None]) + fill * blm[..., None]
Mf = cv2.GaussianBlur(cv2.dilate(M, np.ones((9, 9), np.uint8)), (0, 0), 6)[..., None]  # feather into the untouched texels
res = tex * (1 - Mf) + out * Mf
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(TO, quality=95)
print('NECK_SKIN', TO, 'neck texels', int(neck.sum()), 'blotch', int(bl.sum()), 'gain med', float(np.median(gain[tv[neck], tu[neck]])))
